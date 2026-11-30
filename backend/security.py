from __future__ import annotations

import ipaddress
import json
import logging
import os
import time
from collections import deque
from typing import Any
from urllib.parse import urlparse

logger = logging.getLogger("gramsetu")


def _trusted_proxy_entries() -> list[str]:
    raw = (os.environ.get("TRUSTED_PROXIES") or "").strip()
    if not raw:
        return []
    return [part.strip() for part in raw.split(",") if part.strip()]


def _is_trusted_proxy(addr: str, entries: list[str]) -> bool:
    candidate = addr.strip()
    if not candidate or not entries:
        return False
    for entry in entries:
        if candidate == entry:
            return True
        try:
            net = ipaddress.ip_network(entry, strict=False)
            ip = ipaddress.ip_address(candidate)
            if ip in net:
                return True
        except ValueError:
            continue
    return False


def client_ip_for_request(request: Any) -> str:
    remote = request.client.host if getattr(request, "client", None) else "unknown"
    trusted = _trusted_proxy_entries()
    if not trusted or not _is_trusted_proxy(remote, trusted):
        return remote
    xff = (request.headers.get("x-forwarded-for") or "").strip()
    if not xff:
        return remote
    hops = [part.strip() for part in xff.split(",") if part.strip()]
    for hop in reversed(hops):
        if not _is_trusted_proxy(hop, trusted):
            return hop
    return hops[0] if hops else remote


def is_allowed_origin(headers: Any, request_host: str = "") -> bool:
    if headers.get("sec-fetch-site") == "cross-site":
        return False
    origin = (headers.get("origin") or "").strip()
    if not origin:
        return True
    if origin.lower() == "null":
        return False
    parsed = urlparse(origin)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return False
    origin_host = parsed.netloc.lower()
    allowed_hosts: set[str] = set()
    host_header = (request_host or headers.get("host") or "").strip().lower()
    if host_header:
        allowed_hosts.add(host_header)
    public_base = (os.environ.get("PUBLIC_BASE_URL") or "").strip()
    if public_base:
        pub_parsed = urlparse(public_base)
        if pub_parsed.netloc:
            allowed_hosts.add(pub_parsed.netloc.lower())
    if not allowed_hosts:
        return True
    return origin_host in allowed_hosts


def log_structured_turn(
    *,
    request_id: str,
    channel: str,
    language: str,
    tools: list[str],
    latency_ms: float,
    error_type: str = "",
) -> None:
    payload = {
        "request_id": request_id,
        "channel": channel,
        "language": language,
        "tools": tools,
        "latency_ms": latency_ms,
        "error_type": error_type or None,
    }
    logger.info("turn_log %s", json.dumps(payload, ensure_ascii=False))


class RateLimiter:
    """In-memory per-IP sliding-window rate limiter with bounded bucket map."""

    def __init__(self, limit: int, window_seconds: int = 60, max_keys: int = 10_000) -> None:
        self.limit = limit
        self.window = window_seconds
        self.max_keys = max_keys
        self._hits: dict[str, deque[float]] = {}

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        cutoff = now - self.window
        if key not in self._hits and len(self._hits) >= self.max_keys:
            oldest = next(iter(self._hits))
            self._hits.pop(oldest, None)
        bucket = self._hits.setdefault(key, deque())
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        if len(bucket) >= self.limit:
            return False
        bucket.append(now)
        return True

