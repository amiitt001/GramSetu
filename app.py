from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
import logging
import mimetypes
import os
import re
import secrets
from pathlib import Path
from typing import Any
from urllib.parse import unquote

import uvicorn
from fastapi import FastAPI, Request, Response, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from backend.channels.assistant import AssistantService, assistant_offline_cache
from backend.channels.district import create_district_handler
from backend.channels.http import read_json_input
from backend.channels.loss import loss_turn, submit_loss_report
from backend.channels.mobile import mobile_answer, mobile_report
from backend.channels.voice import create_phone_webhook
from backend.channels.whatsapp import create_whatsapp_handler
from backend.security import RateLimiter, client_ip_for_request, is_allowed_origin
from backend.services.gemini_rag import gemini_configured
from backend.services.speech import bhashini_configured, check_bhashini_languages, handle_voice, wispr_configured
from backend.store import ApiError, invalid, open_store

logging.basicConfig(
    level=os.environ.get("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("gramsetu.gateway")

ROOT = Path(__file__).resolve().parent
PUBLIC_DIR = ROOT / "public"
OFFLINE_ASSET_RE = re.compile(r"\.(?:js|css|png|webp|svg|webmanifest)$")
SPEECH_ROUTE_RE = re.compile(r"^/api/(voice|mobile|whatsapp|loss)/(status|asr|tts|translate|wispr)$")
FARMER_COOKIE = "gramsetu_farmer"
FARMER_ID_RE = re.compile(r"^[A-Za-z0-9_-]{12,80}$")

MIME_TYPES = {
    ".webmanifest": "application/manifest+json",
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".mjs": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json",
    ".svg": "image/svg+xml",
    ".webp": "image/webp",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".ico": "image/x-icon",
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav",
    ".ogg": "audio/ogg",
    ".woff2": "font/woff2",
    ".woff": "font/woff",
    ".ttf": "font/ttf",
}


def _serve_public_file(request: Request, pathname: str) -> Response:
    try:
        requested = unquote(pathname)
    except Exception as exc:
        raise invalid("Invalid URL.") from exc
    if "\x00" in requested or any(seg.startswith(".") for seg in requested.split("/")):
        raise invalid("File not found.", 404)

    rel = "index.html" if requested == "/" else requested.lstrip("/")
    target = (PUBLIC_DIR / rel).resolve()
    try:
        target.relative_to(PUBLIC_DIR.resolve())
    except ValueError as exc:
        raise invalid("File not found.", 404) from exc
    if not target.is_file():
        raise invalid("File not found.", 404)

    size = target.stat().st_size
    content_type = MIME_TYPES.get(target.suffix.lower()) or mimetypes.guess_type(target.name)[0] or "application/octet-stream"
    headers = {"Accept-Ranges": "bytes", "Cache-Control": "no-cache"}

    range_header = request.headers.get("range")
    if range_header:
        match = re.match(r"^bytes=(\d*)-(\d*)$", range_header)
        if not match or (not match.group(1) and not match.group(2)):
            return Response(status_code=416, headers={**headers, "Content-Range": f"bytes */{size}"})
        start = int(match.group(1)) if match.group(1) else max(0, size - int(match.group(2)))
        end = min(size - 1, int(match.group(2))) if (match.group(1) and match.group(2)) else size - 1
        if start > end or start >= size:
            return Response(status_code=416, headers={**headers, "Content-Range": f"bytes */{size}"})
        data = target.read_bytes()[start : end + 1]
        headers["Content-Range"] = f"bytes {start}-{end}/{size}"
        headers["Content-Length"] = str(len(data))
        return Response(
            content=b"" if request.method == "HEAD" else data,
            status_code=206,
            media_type=content_type,
            headers=headers,
        )

    data = b"" if request.method == "HEAD" or size == 0 else target.read_bytes()
    headers["Content-Length"] = str(size)
    return Response(content=data, status_code=200, media_type=content_type, headers=headers)


def _resolve_farmer_id(cookies: dict[str, str]) -> tuple[str, bool]:
    existing = cookies.get(FARMER_COOKIE) or ""
    if FARMER_ID_RE.match(existing):
        return existing, False
    return secrets.token_urlsafe(24), True


def _set_farmer_cookie(response: Response, farmer_id: str) -> None:
    response.set_cookie(
        key=FARMER_COOKIE,
        value=farmer_id,
        path="/api",
        httponly=True,
        samesite="lax",
        max_age=30 * 86400,
        secure=(os.environ.get("PUBLIC_BASE_URL") or "").startswith("https://"),
    )


def create_app(
    *,
    directory: str | Path | None = None,
    phone_config: dict[str, Any] | None = None,
    staff_config: dict[str, Any] | None = None,
    public_rate_limit: int = 120,
    speech_rate_limit: int = 40,
) -> FastAPI:
    data_dir = directory or os.environ.get("DATA_DIR") or (ROOT / ".data")
    store = open_store(data_dir)
    phone_cfg = phone_config or {}
    staff_cfg = staff_config or {}
    phone_handler = create_phone_webhook(store, auth_token=phone_cfg.get("authToken"), base_url=phone_cfg.get("baseURL"))
    district_handler = create_district_handler(store, officer_key=staff_cfg.get("officerKey"), kvk_key=staff_cfg.get("kvkKey"))
    wa_message, wa_incoming = create_whatsapp_handler(store, auth_token=phone_cfg.get("authToken"), base_url=phone_cfg.get("baseURL"))
    assistant_service = AssistantService(store)

    public_limiter = RateLimiter(limit=public_rate_limit, window_seconds=60)
    speech_limiter = RateLimiter(limit=speech_rate_limit, window_seconds=60)

    store.prune_expired()

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        async def _retention_loop() -> None:
            while True:
                await asyncio.sleep(3600)
                store.prune_expired()

        task = asyncio.create_task(_retention_loop())
        try:
            yield
        finally:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

    api = FastAPI(title="GramSetu", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)

    @api.middleware("http")
    async def security_headers(request: Request, call_next):
        route = request.url.path
        request_id = secrets.token_hex(6)
        request.state.request_id = request_id
        client_ip = client_ip_for_request(request)
        is_webhook = route in ("/phone/incoming", "/api/voice/incoming", "/api/voice/completed", "/api/whatsapp/incoming")
        if not is_webhook and request.method not in ("GET", "HEAD", "OPTIONS"):
            if not is_allowed_origin(request.headers, request.headers.get("host") or ""):
                return JSONResponse({"error": "Cross-origin request denied."}, status_code=403, headers={"X-Content-Type-Options": "nosniff"})

        if route.startswith("/api/") and request.method == "POST":
            if SPEECH_ROUTE_RE.match(route) and not route.endswith("/status"):
                if not speech_limiter.allow(client_ip):
                    return JSONResponse({"error": "Too many voice requests. Please wait a moment."}, status_code=429, headers={"X-Content-Type-Options": "nosniff"})
            elif not is_webhook and not route.startswith("/api/district/"):
                if not public_limiter.allow(client_ip):
                    return JSONResponse({"error": "Too many requests. Please wait a moment."}, status_code=429, headers={"X-Content-Type-Options": "nosniff"})

        try:
            response = await call_next(request)
        except ApiError as err:
            response = JSONResponse(
                {"error": "Service unavailable. Please try again." if err.status >= 500 else err.message},
                status_code=err.status,
            )
        except Exception as exc:
            logger.exception("Unhandled error on %s %s: %s", request.method, route, type(exc).__name__)
            response = JSONResponse({"error": "Service unavailable. Please try again."}, status_code=500)
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @api.api_route("/phone/incoming", methods=["POST", "GET", "HEAD"])
    @api.api_route("/api/voice/incoming", methods=["POST", "GET", "HEAD"])
    @api.api_route("/api/voice/completed", methods=["POST", "GET", "HEAD"])
    async def phone_routes(request: Request):
        if request.method != "POST":
            raise invalid("POST required.", 405)
        return await phone_handler(request)

    @api.post("/api/whatsapp/incoming")
    async def whatsapp_incoming_route(request: Request):
        return await wa_incoming(request)

    @api.get("/api/mobile/offline-assets")
    async def offline_assets():
        assets = []
        for path in sorted(PUBLIC_DIR.rglob("*")):
            if path.is_file():
                rel = path.relative_to(PUBLIC_DIR).as_posix()
                if rel != "sw.js" and not rel.startswith("audio/") and OFFLINE_ASSET_RE.search(rel):
                    assets.append("/" + rel)
        return JSONResponse(["/", "/api/assistant/offline-cache", *assets], status_code=200)

    @api.get("/api/health")
    async def health():
        return JSONResponse(
            {
                "ok": True,
                "runtime": "python-fastapi",
                "bhashini": bhashini_configured(),
                "bhashiniLanguages": await check_bhashini_languages(),
                "wispr": wispr_configured(),
                "gemini": gemini_configured(),
            },
            status_code=200,
        )

    @api.api_route("/api/district/{subpath:path}", methods=["GET", "POST", "PATCH", "DELETE"])
    async def district_routes(request: Request, subpath: str):
        return await district_handler(request, subpath)

    @api.get("/api/whatsapp/updates")
    @api.get("/api/mobile/updates")
    async def approved_updates():
        return JSONResponse({"posts": store.approved_posts()}, status_code=200)

    @api.post("/api/whatsapp/messages")
    async def whatsapp_message_route(request: Request):
        return JSONResponse(wa_message(await read_json_input(request, 256 * 1024)), status_code=200)

    @api.post("/api/mobile/advisories")
    async def mobile_advisories_route(request: Request):
        return JSONResponse(mobile_answer(await read_json_input(request)), status_code=200)

    @api.post("/api/mobile/reports")
    async def mobile_reports_route(request: Request):
        return JSONResponse(mobile_report(store, await read_json_input(request, 256 * 1024)), status_code=200)

    @api.post("/api/loss/turn")
    async def loss_turn_route(request: Request):
        return JSONResponse(loss_turn(await read_json_input(request, 256 * 1024)), status_code=200)

    @api.post("/api/loss/reports")
    async def loss_reports_route(request: Request):
        farmer_id, is_new = _resolve_farmer_id(request.cookies)
        payload = await read_json_input(request, 256 * 1024)
        if not payload.get("farmerId"):
            payload["farmerId"] = farmer_id
        res = JSONResponse(submit_loss_report(store, payload), status_code=200)
        if is_new:
            _set_farmer_cookie(res, farmer_id)
        return res

    @api.post("/api/mobile/assistant/start")
    @api.post("/api/assistant/start")
    async def assistant_start_route(request: Request):
        farmer_id, is_new = _resolve_farmer_id(request.cookies)
        body = await request.body()
        data = await read_json_input(request) if body.strip() else {}
        res = JSONResponse(assistant_service.start(farmer_id, data), status_code=200)
        if is_new:
            _set_farmer_cookie(res, farmer_id)
        return res

    @api.post("/api/mobile/assistant/turn")
    @api.post("/api/assistant/turn")
    async def assistant_turn_route(request: Request):
        farmer_id, is_new = _resolve_farmer_id(request.cookies)
        payload = await read_json_input(request, 256 * 1024)
        req_id = getattr(request.state, "request_id", secrets.token_hex(6))
        channel = "mobile" if request.url.path.startswith("/api/mobile/") else "web_rest"
        res = JSONResponse(await assistant_service.turn(farmer_id, payload, request_id=req_id, channel=channel), status_code=200)
        if is_new:
            _set_farmer_cookie(res, farmer_id)
        return res

    @api.get("/api/assistant/profile")
    async def assistant_get_profile_route(request: Request):
        farmer_id, is_new = _resolve_farmer_id(request.cookies)
        res = JSONResponse({"profile": store.get_profile(farmer_id)}, status_code=200)
        if is_new:
            _set_farmer_cookie(res, farmer_id)
        return res

    @api.post("/api/assistant/profile")
    async def assistant_put_profile_route(request: Request):
        farmer_id, is_new = _resolve_farmer_id(request.cookies)
        res = JSONResponse({"profile": store.put_profile(await read_json_input(request), farmer_id=farmer_id)}, status_code=200)
        if is_new:
            _set_farmer_cookie(res, farmer_id)
        return res

    @api.delete("/api/assistant/profile")
    async def assistant_delete_profile_route(request: Request):
        farmer_id, _ = _resolve_farmer_id(request.cookies)
        result = store.delete_farmer_data(farmer_id)
        return JSONResponse(result, status_code=200)

    @api.get("/api/mobile/assistant/offline-cache")
    @api.get("/api/assistant/offline-cache")
    async def assistant_offline_cache_route():
        return JSONResponse(assistant_offline_cache(), status_code=200)

    @api.websocket("/api/ws/voice")
    async def voice_websocket(websocket: WebSocket):
        if not is_allowed_origin(websocket.headers, websocket.headers.get("host") or ""):
            await websocket.close(code=1008)
            return
        await websocket.accept()
        farmer_id, _ = _resolve_farmer_id(websocket.cookies)
        try:
            while True:
                msg = await websocket.receive_json()
                if not isinstance(msg, dict):
                    await websocket.send_json({"type": "error", "error": "Expected JSON object."})
                    continue
                if msg.get("action") == "start":
                    await websocket.send_json({"type": "turn", **assistant_service.start(farmer_id, msg)})
                else:
                    out = await assistant_service.turn(farmer_id, msg, request_id=secrets.token_hex(6), channel="web_ws")
                    await websocket.send_json({"type": "turn", **out})
        except WebSocketDisconnect:
            pass
        except ApiError as err:
            await websocket.send_json({"type": "error", "error": err.message})
            await websocket.close(code=1008)
        except Exception as exc:
            logger.warning("WebSocket voice error: %s", type(exc).__name__)
            await websocket.close(code=1011)

    @api.post("/api/voice/cases")
    async def voice_cases_route(request: Request):
        data = await read_json_input(request)
        if data.get("shareConsent") is not True and not (data.get("status") == "callback" and data.get("consent") is True):
            raise invalid("Permission to share this call is required.", 403)
        row = store.put_case({**data, "source": "call", "shareConsent": True})
        return JSONResponse({"case": {"id": row["id"], "status": row["status"]}}, status_code=200)

    @api.api_route("/api/{channel}/{task}", methods=["GET", "POST"])
    async def speech_routes(request: Request, channel: str, task: str):
        match = SPEECH_ROUTE_RE.match(request.url.path)
        if channel == "mobile" and task == "status" and request.method == "GET":
            return JSONResponse({"bhashini": bhashini_configured(), "wispr": wispr_configured(), "assistant": True})
        if match:
            return await handle_voice(request, match.group(2))
        raise invalid("Unknown API route.", 404)

    @api.api_route("/api/{rest:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
    async def unknown_api():
        raise invalid("Unknown API route.", 404)

    @api.api_route("/{full_path:path}", methods=["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE"])
    async def static_files(request: Request, full_path: str):
        if request.method not in ("GET", "HEAD"):
            raise invalid("Method not allowed.", 405)
        return _serve_public_file(request, "/" + full_path if full_path else "/")

    return api


if __name__ == "__main__":
    port = int(os.environ.get("PORT") or "3000")
    host = os.environ.get("HOST") or "127.0.0.1"
    logger.info("GramSetu (Python/FastAPI) listening at http://%s:%s", host, port)
    uvicorn.run(create_app(), host=host, port=port, log_level="warning")
