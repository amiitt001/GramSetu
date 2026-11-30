from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import secrets
import threading
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Literal, NotRequired, TypedDict

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ID_RE = re.compile(r"^[a-zA-Z0-9_-]{1,100}$")
PHONE_RE = re.compile(r"^\+?[\d ()-]{7,25}$")
JPEG_DATA_URL_RE = re.compile(r"^data:image/jpeg;base64,/9j/[A-Za-z0-9+/]+=*$")


class ApiError(Exception):
    def __init__(self, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status = status


def invalid(message: str, status: int = 400) -> ApiError:
    return ApiError(message, status)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def retention_days_from_env() -> int:
    raw = (os.environ.get("RETENTION_DAYS") or "30").strip()
    try:
        return max(1, int(raw))
    except ValueError:
        return 30


def _parse_iso(ts: Any) -> datetime | None:
    if not isinstance(ts, str) or not ts.strip():
        return None
    try:
        dt = datetime.fromisoformat(ts.strip().replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _one_of(value: Any, allowed: list[str], label: str) -> str:
    if value not in allowed:
        raise invalid(f"Invalid {label}.")
    return value


def _field(value: Any, max_len: int = 160) -> str:
    if value is None:
        return ""
    if not isinstance(value, str) or len(value.strip()) > max_len:
        raise invalid("Invalid text field.")
    return value.strip()


def _identifier(value: Any) -> str:
    if value is None or value == "":
        return str(uuid.uuid4())
    if not isinstance(value, str) or not ID_RE.match(value):
        raise invalid("Invalid record ID.")
    return value


def _symptom_list(value: Any) -> list[str]:
    if not isinstance(value, list) or len(value) > 12:
        raise invalid("Invalid symptoms.")
    return [item for item in (_field(v, 160) for v in value) if item]


def _is_phone(value: str) -> bool:
    if value == "DEMO-LINE-01":
        return True
    digits = re.sub(r"\D", "", value)
    return bool(PHONE_RE.match(value) and 7 <= len(digits) <= 15)


class StoreState(TypedDict):
    cases: list[dict[str, Any]]
    posts: list[dict[str, Any]]
    profiles: NotRequired[dict[str, dict[str, Any]]]
    profile: NotRequired[dict[str, Any]]  # Legacy default profile.


class Store:
    def __init__(self, directory: str | Path) -> None:
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        try:
            os.chmod(self.directory, 0o700)
        except OSError:
            pass
        self._lock = threading.Lock()
        self._file = self.directory / "state.json"
        self._key_file = self.directory / "contact.key"
        self._key: bytes | None = None

        state: StoreState
        if self._file.exists():
            state = json.loads(self._file.read_text("utf-8"))
        else:
            state = {"cases": [], "posts": []}
        if not isinstance(state.get("cases"), list) or not isinstance(state.get("posts"), list):
            raise ValueError("Invalid state file.")
        self._state: StoreState = state

        if any("phone" in row for row in self._state["cases"]):
            migrated = []
            for row in self._state["cases"]:
                copy = dict(row)
                raw_phone = copy.pop("phone", "")
                copy["contact"] = copy.get("contact") or self._seal(raw_phone)
                migrated.append(copy)
            self._commit({**self._state, "cases": migrated})

    def _contact_key(self) -> bytes:
        if self._key is None:
            if not self._key_file.exists():
                if any(row.get("contact") for row in self._state["cases"]):
                    raise RuntimeError("Restore contact.key from the data backup.")
                raw_key = secrets.token_bytes(32)
                fd = os.open(self._key_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                try:
                    os.write(fd, raw_key)
                    os.fsync(fd)
                finally:
                    os.close(fd)
            self._key = self._key_file.read_bytes()
        return self._key

    def _seal(self, phone: str) -> str:
        if not phone:
            return ""
        iv = secrets.token_bytes(12)
        encrypted = AESGCM(self._contact_key()).encrypt(iv, phone.encode("utf-8"), None)
        ct, tag = encrypted[:-16], encrypted[-16:]
        return ".".join(base64.b64encode(part).decode("ascii") for part in (iv, tag, ct))

    def _case_view(self, record: dict[str, Any]) -> dict[str, Any]:
        view = {k: v for k, v in record.items() if k not in ("contact", "photo")}
        phone = ""
        contact = record.get("contact")
        if contact:
            iv, tag, ct = (base64.b64decode(part) for part in contact.split("."))
            phone = AESGCM(self._contact_key()).decrypt(iv, ct + tag, None).decode("utf-8")
        view["phone"] = phone
        view["hasPhoto"] = bool(record.get("photo"))
        return view

    def _commit(self, updated: StoreState) -> None:
        tmp = self._file.with_suffix(".json.tmp")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        try:
            os.write(fd, json.dumps(updated, ensure_ascii=False).encode("utf-8"))
            os.fsync(fd)
        finally:
            os.close(fd)
        os.replace(tmp, self._file)
        self._state = updated

    def _replace(self, collection: Literal["cases", "posts"], row: dict[str, Any]) -> dict[str, Any]:
        updated = self._state.copy()
        updated[collection] = [row, *[other for other in self._state[collection] if other.get("id") != row["id"]]]
        self._commit(updated)
        return row

    def approved_posts(self) -> list[dict[str, Any]]:
        with self._lock:
            return [dict(post) for post in self._state["posts"] if post.get("status") == "approved"]

    def get_profile(self, farmer_id: str = "default") -> dict[str, Any]:
        with self._lock:
            profiles = self._state.get("profiles")
            if isinstance(profiles, dict) and isinstance(profiles.get(farmer_id), dict):
                return dict(profiles[farmer_id])
            legacy_profile = self._state.get("profile")
            if farmer_id == "default" and isinstance(legacy_profile, dict):
                return dict(legacy_profile)
            return {}

    def put_profile(self, data: dict[str, Any], farmer_id: str = "default") -> dict[str, Any]:
        with self._lock:
            lang = data.get("language") if data.get("language") in ("hi", "pa", "or", "bn", "mr", "") else ""
            crops_raw = data.get("crops")
            if not isinstance(crops_raw, list):
                crops_raw = []
            profile = {
                "name": _field(data.get("name"), 80),
                "language": lang,
                "village": _field(data.get("village"), 100),
                "crops": [_field(c, 60) for c in crops_raw[:8] if isinstance(c, str) and c.strip()],
                "consentAt": _now_iso(),
            }
            profiles = dict(self._state.get("profiles") or {})
            if len(profiles) >= 5000 and farmer_id not in profiles:
                profiles.pop(next(iter(profiles)), None)
            profiles[farmer_id] = profile
            self._commit({**self._state, "profiles": profiles})
            return dict(profile)

    def delete_farmer_data(self, farmer_id: str = "default") -> dict[str, Any]:
        with self._lock:
            profiles = dict(self._state.get("profiles") or {})
            profile_deleted = profiles.pop(farmer_id, None) is not None
            updated: StoreState = {**self._state, "profiles": profiles}
            if farmer_id == "default" and "profile" in updated:
                updated.pop("profile", None)
                profile_deleted = True

            old_cases = self._state.get("cases", [])
            kept_cases = [c for c in old_cases if c.get("farmerId") != farmer_id]
            deleted_cases = len(old_cases) - len(kept_cases)
            if deleted_cases:
                updated["cases"] = kept_cases

            if profile_deleted or deleted_cases:
                self._commit(updated)
            return {
                "deleted": bool(profile_deleted or deleted_cases),
                "deletedProfile": profile_deleted,
                "deletedCases": deleted_cases,
            }

    def delete_profile(self, farmer_id: str = "default") -> bool:
        return bool(self.delete_farmer_data(farmer_id)["deleted"])

    def prune_expired(self, retention_days: int | None = None, *, now: datetime | None = None) -> dict[str, int]:
        days = max(1, int(retention_days)) if retention_days is not None else retention_days_from_env()
        cutoff = (now or datetime.now(timezone.utc)) - timedelta(days=days)
        with self._lock:
            old_cases = self._state.get("cases", [])
            kept_cases: list[dict[str, Any]] = []
            removed_cases = 0
            removed_photos = 0
            for row in old_cases:
                dt = _parse_iso(row.get("updatedAt") or row.get("createdAt"))
                if dt is not None and dt < cutoff:
                    removed_cases += 1
                    if row.get("photo"):
                        removed_photos += 1
                else:
                    kept_cases.append(row)
            if removed_cases:
                self._commit({**self._state, "cases": kept_cases})
            return {"removedCases": removed_cases, "removedPhotos": removed_photos}

    def snapshot(self) -> dict[str, list[dict[str, Any]]]:
        with self._lock:
            return {
                "posts": [dict(post) for post in self._state["posts"]],
                "cases": [self._case_view(case) for case in self._state["cases"]],
            }

    def photo(self, case_id: str) -> str | None:
        with self._lock:
            for row in self._state["cases"]:
                if row.get("id") == case_id:
                    return row.get("photo") or None
            return None

    def put_case(self, data: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            case_id = _identifier(data.get("id"))
            old = next((row for row in self._state["cases"] if row.get("id") == case_id), None)
            now = _now_iso()
            status = _one_of(data.get("status") if data.get("status") is not None else "advice", ["advice", "callback"], "case status")
            source = _one_of(data.get("source") if data.get("source") is not None else "call", ["call", "helper", "field"], "case source")
            if old and old.get("source") != source:
                raise invalid("Record ID belongs to another channel.", 409)
            if old and (old.get("status") == "resolved" or (old.get("status") == "callback" and status == "advice")):
                return self._case_view(old)

            consent = data.get("consent") is True
            contact_allowed = consent and status == "callback"
            village = _field(data.get("village")) if (source != "call" or contact_allowed) else ""
            phone = _field(data.get("phone"), 32) if contact_allowed else ""
            if status == "callback" and not (consent and _is_phone(phone) and village):
                raise invalid("Callback requires permission, a callback line and a village.")

            harvest_kg = data.get("harvestKg")
            if harvest_kg is not None:
                if (
                    source != "field"
                    or isinstance(harvest_kg, bool)
                    or not isinstance(harvest_kg, (int, float))
                    or harvest_kg <= 0
                    or harvest_kg > 1_000_000
                ):
                    raise invalid("Invalid harvest weight.")
            created_at = old["createdAt"] if old else now
            harvest = None
            if harvest_kg is not None:
                receipt_input = json.dumps([case_id, village, _field(data.get("crop")), harvest_kg, created_at], separators=(",", ":"))
                harvest = {
                    "weightKg": harvest_kg,
                    "receipt": hashlib.sha256(receipt_input.encode("utf-8")).hexdigest(),
                }

            loss_report = None
            if data.get("lossReport") is not None:
                lr = data["lossReport"]
                if not isinstance(lr, dict):
                    raise invalid("Invalid crop-loss report.")
                loss_report = {
                    "referenceId": _field(lr.get("referenceId"), 64),
                    "cause": _field(lr.get("cause"), 160),
                    "area": _field(lr.get("area"), 80),
                    "lossDate": _field(lr.get("lossDate"), 80),
                    "readyToSubmit": lr.get("readyToSubmit") is True,
                }

            sms_summary = old.get("smsSummary") if old else None
            if data.get("smsSummary") is not None:
                sm = data["smsSummary"]
                if not isinstance(sm, dict):
                    raise invalid("Invalid SMS summary.")
                sms_summary = {
                    "status": _field(sm.get("status") or "simulated", 32),
                    "text": _field(sm.get("text"), 2200),
                    "whatsappText": _field(sm.get("whatsappText") or "", 2400),
                    "createdAt": _field(sm.get("createdAt") or now, 64),
                }

            photo = _field(data.get("photo"), 2_800_000) if source != "call" else ""
            if photo and not JPEG_DATA_URL_RE.match(photo):
                raise invalid("Attach a JPEG crop photo.")

            row = self._replace(
                "cases",
                {
                    "id": case_id,
                    "status": status,
                    "source": source,
                    "consent": contact_allowed,
                    "contact": self._seal(phone),
                    "village": village,
                    "photo": photo,
                    "harvest": harvest,
                    "lossReport": loss_report,
                    "shareConsent": data.get("shareConsent") is True,
                    "consentAt": _field(data.get("consentAt"), 64) or (old or {}).get("consentAt") or (now if data.get("shareConsent") is True or contact_allowed else ""),
                    "consentPurpose": _field(data.get("consentPurpose"), 120) or (old or {}).get("consentPurpose") or "",
                    "farmerId": _field(data.get("farmerId"), 64) or (old or {}).get("farmerId") or "",
                    "question": _field(data.get("question"), 1200),
                    "crop": _field(data.get("crop")),
                    "symptoms": _symptom_list(data.get("symptoms") if data.get("symptoms") is not None else []),
                    "duration": _field(data.get("duration")),
                    "insects": _field(data.get("insects")),
                    "advice": _field(data.get("advice"), 2200),
                    "language": _field(data.get("language"), 32),
                    "smsSummary": sms_summary,
                    "createdAt": created_at,
                    "updatedAt": now,
                },
            )
            return self._case_view(row)

    def finish_call(self, case_id: str) -> None:
        with self._lock:
            row = next((item for item in self._state["cases"] if item.get("id") == case_id and item.get("source") == "call"), None)
            if not row or not row.get("advice") or row.get("smsSummary"):
                return
            self._replace(
                "cases",
                {
                    **row,
                    "smsSummary": {"status": "simulated", "text": row["advice"], "createdAt": _now_iso()},
                },
            )

    def resolve_case(self, case_id: str) -> dict[str, Any]:
        with self._lock:
            row = next((item for item in self._state["cases"] if item.get("id") == case_id), None)
            if not row:
                raise invalid("Case not found.", 404)
            if row.get("status") == "resolved":
                return self._case_view(row)
            return self._case_view(self._replace("cases", {**row, "status": "resolved", "updatedAt": _now_iso()}))

    def put_post(self, data: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            post_id = _identifier(data.get("id"))
            old = next((row for row in self._state["posts"] if row.get("id") == post_id), None)
            if old and old.get("status") == "approved":
                req_text = data.get("text")
                if isinstance(req_text, str):
                    req_text = req_text.strip()
                if (
                    req_text == old.get("text")
                    and data.get("status") == "approved"
                    and data.get("type") == old.get("type")
                    and (data.get("village") or "") == old.get("village", "")
                    and (data.get("delivery") or "") == (old.get("delivery") or "")
                ):
                    return dict(old)
                raise invalid("This entry has already been approved.", 409)

            text = _field(data.get("text"), 4000)
            if not text:
                raise invalid("Enter the field note or advisory first.")
            now = _now_iso()
            post_type = _one_of(data.get("type"), ["note", "advisory"], "entry type")
            status = _one_of(data.get("status") if data.get("status") is not None else "draft", ["draft", "approved"], "approval status")
            delivery = data.get("delivery") or None
            post: dict[str, Any] = {
                "id": post_id,
                "text": text,
                "type": post_type,
                "status": status,
                "approvedBy": _field(data.get("approvedBy")) if status == "approved" else "",
                "village": _field(data.get("village")),
                "createdAt": old["createdAt"] if old else now,
                "updatedAt": now,
            }
            if delivery:
                post["delivery"] = delivery
            if delivery and status == "approved":
                post["broadcast"] = {
                    "channel": delivery,
                    "status": "simulated",
                    "sentCount": 0,
                    "approvedAt": now,
                }
            return dict(self._replace("posts", post))


def open_store(directory: str | Path) -> Store:
    return Store(directory)

