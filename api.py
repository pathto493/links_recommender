"""Minimal FastAPI REST adapter for the Eagles Wing ML recommendation engine.

Preserves engine.py, artifacts, and the existing GET /health and POST /recommend
JSON contracts while adding production API safeguards:
- Strict request payload validation
- True streaming request-body byte limit (Content-Length + chunked enforcement)
- In-memory sliding-window rate limiting on POST /recommend
- Configurable CORS origins
- Artifact readiness endpoint (GET /ready) without forcing model downloads
"""
from __future__ import annotations

from collections import deque
from contextlib import asynccontextmanager
import json
import math
import os
from pathlib import Path
import threading
import time
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import numpy as np
from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr, field_validator
from starlette.types import ASGIApp, Message, Receive, Scope, Send

import engine

SERVICE_NAME = "eagles-wing-recommendations"
DEFAULT_MAX_REQUEST_BYTES = 8192
DEFAULT_RATE_LIMIT_REQUESTS = 30
DEFAULT_RATE_LIMIT_WINDOW_SECONDS = 60
LOCALHOST_ORIGINS = ("http://localhost:3000", "http://127.0.0.1:3000")


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int, minimum: int = 1) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        value = int(raw.strip())
    except ValueError:
        return default
    return max(minimum, value)


def parse_allowed_origins(
    single_origin: str | None = None,
    multi_origins: str | None = None,
    allow_localhost: bool = True,
) -> list[str]:
    """Build a deduplicated allow-list of browser CORS origins."""
    origins: list[str] = []
    seen: set[str] = set()

    def _add(candidate: str) -> None:
        cleaned = candidate.strip().rstrip("/")
        if not cleaned or cleaned == "*":
            return
        if not (cleaned.startswith("http://") or cleaned.startswith("https://")):
            return
        if cleaned not in seen:
            seen.add(cleaned)
            origins.append(cleaned)

    if allow_localhost:
        for origin in LOCALHOST_ORIGINS:
            _add(origin)
    if single_origin:
        _add(single_origin)
    if multi_origins:
        for item in multi_origins.split(","):
            _add(item)
    return origins


class RequestSizeLimitMiddleware:
    """ASGI middleware enforcing a hard byte limit on incoming HTTP request bodies.

    Checks Content-Length as a fast path and also counts actual bytes received
    from the ASGI receive channel before invoking the downstream app so chunked
    or spoofed requests cannot bypass the limit.
    """

    def __init__(self, app: ASGIApp, max_bytes: int = DEFAULT_MAX_REQUEST_BYTES) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = {k.lower(): v for k, v in scope.get("headers", [])}
        raw_content_length = headers.get(b"content-length")
        if raw_content_length is not None:
            try:
                content_length = int(raw_content_length.decode("ascii"))
                if content_length < 0:
                    raise ValueError("negative content-length")
            except (UnicodeDecodeError, ValueError):
                response = JSONResponse({"error": "invalid Content-Length header"}, status_code=400)
                await response(scope, receive, send)
                return
            if content_length > self.max_bytes:
                response = JSONResponse({"error": "request too large"}, status_code=413)
                await response(scope, receive, send)
                return

        method = scope.get("method", "GET").upper()
        has_body_header = b"content-length" in headers or b"transfer-encoding" in headers
        if method in {"GET", "HEAD", "OPTIONS"} and not has_body_header:
            await self.app(scope, receive, send)
            return

        chunks: list[bytes] = []
        bytes_received = 0
        disconnected = False

        while True:
            message = await receive()
            msg_type = message.get("type")
            if msg_type == "http.disconnect":
                disconnected = True
                break
            if msg_type != "http.request":
                continue
            chunk = message.get("body", b"")
            bytes_received += len(chunk)
            if bytes_received > self.max_bytes:
                response = JSONResponse({"error": "request too large"}, status_code=413)
                await response(scope, receive, send)
                return
            if chunk:
                chunks.append(chunk)
            if not message.get("more_body", False):
                break

        if disconnected:
            return

        full_body = b"".join(chunks)
        body_sent = False

        async def replay_receive() -> Message:
            nonlocal body_sent
            if not body_sent:
                body_sent = True
                return {"type": "http.request", "body": full_body, "more_body": False}
            return await receive()

        await self.app(scope, replay_receive, send)


class SlidingWindowRateLimiter:
    """Thread-safe in-memory sliding-window rate limiter keyed by client IP.

    Suitable for single-instance deployments. For multi-worker or multi-replica
    deployments, enforce rate limits at the edge proxy or back with Redis.
    """

    def __init__(
        self,
        max_requests: int = DEFAULT_RATE_LIMIT_REQUESTS,
        window_seconds: int = DEFAULT_RATE_LIMIT_WINDOW_SECONDS,
        max_keys: int = 10_000,
    ) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.max_keys = max_keys
        self._lock = threading.Lock()
        self._hits: dict[str, deque[float]] = {}

    def check(self, key: str, now: float | None = None) -> tuple[bool, int, int]:
        """Record a hit if allowed.

        Returns:
            (allowed, remaining, retry_after_seconds)
        """
        ts = time.monotonic() if now is None else now
        cutoff = ts - self.window_seconds

        with self._lock:
            bucket = self._hits.get(key)
            if bucket is None:
                if len(self._hits) >= self.max_keys:
                    self._prune(cutoff)
                if len(self._hits) >= self.max_keys:
                    oldest_key = next(iter(self._hits))
                    del self._hits[oldest_key]
                bucket = deque()
                self._hits[key] = bucket

            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= self.max_requests:
                retry_after = max(1, math.ceil(self.window_seconds - (ts - bucket[0])))
                return False, 0, retry_after

            bucket.append(ts)
            remaining = max(0, self.max_requests - len(bucket))
            return True, remaining, 0

    def _prune(self, cutoff: float) -> None:
        expired = [k for k, q in self._hits.items() if not q or q[-1] <= cutoff]
        for k in expired:
            del self._hits[k]


class RecommendRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    text: StrictStr = Field(..., description="User reflection text (1-2000 characters).")
    top_k: StrictInt = Field(5, ge=1, le=10, description="Number of recommendations (1-10).")

    @field_validator("text")
    @classmethod
    def validate_text(cls, value: str) -> str:
        if not value.strip() or len(value) > 2000:
            raise ValueError("text must contain 1–2000 characters")
        return value


def check_artifacts_ready(artifacts_dir: Path | None = None) -> dict[str, Any]:
    """Validate index artifacts on disk without triggering model weight downloads."""
    art_dir = artifacts_dir or engine.ART
    manifest_path = art_dir / "manifest.json"
    catalog_path = art_dir / "catalog.json"
    embeddings_path = art_dir / "embeddings.npy"

    missing = [p.name for p in (manifest_path, catalog_path, embeddings_path) if not p.is_file()]
    if missing:
        raise FileNotFoundError(f"Missing artifact files: {', '.join(missing)}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    vectors = np.load(embeddings_path, mmap_mode="r", allow_pickle=False)

    if not isinstance(manifest, dict) or not isinstance(catalog, list):
        raise ValueError("Invalid manifest or catalog structure")

    expected_count = manifest.get("video_count")
    expected_dims = manifest.get("dimensions")
    if (
        len(catalog) == 0
        or len(catalog) != expected_count
        or vectors.ndim != 2
        or vectors.shape[0] != len(catalog)
        or (expected_dims is not None and vectors.shape[1] != expected_dims)
    ):
        raise ValueError("Index/catalog inconsistency; rebuild artifacts")

    model_loaded = False
    if hasattr(engine.resources, "cache_info"):
        model_loaded = engine.resources.cache_info().currsize > 0

    return {
        "status": "ready",
        "service": SERVICE_NAME,
        "artifacts_valid": True,
        "video_count": len(catalog),
        "dimensions": int(vectors.shape[1]),
        "model": manifest.get("model"),
        "catalog_version": str(manifest.get("catalog_sha256", ""))[:16],
        "model_loaded": model_loaded,
    }


def _client_ip(request: Request, trust_proxy_headers: bool) -> str:
    if trust_proxy_headers:
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            first_ip = forwarded_for.split(",")[0].strip()
            if first_ip:
                return first_ip
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


def create_app(
    *,
    allowed_origins: list[str] | None = None,
    max_request_bytes: int | None = None,
    rate_limit_requests: int | None = None,
    rate_limit_window_seconds: int | None = None,
    trust_proxy_headers: bool | None = None,
    preload_model: bool | None = None,
) -> FastAPI:
    origins = (
        allowed_origins
        if allowed_origins is not None
        else parse_allowed_origins(
            single_origin=os.getenv("EAGLES_WING_ORIGIN"),
            multi_origins=os.getenv("EAGLES_WING_ORIGINS"),
            allow_localhost=_env_bool("EAGLES_WING_ALLOW_LOCALHOST", True),
        )
    )
    max_bytes = (
        max_request_bytes
        if max_request_bytes is not None
        else _env_int("MAX_REQUEST_BYTES", DEFAULT_MAX_REQUEST_BYTES, minimum=128)
    )
    rl_requests = (
        rate_limit_requests
        if rate_limit_requests is not None
        else _env_int("RATE_LIMIT_REQUESTS", DEFAULT_RATE_LIMIT_REQUESTS, minimum=1)
    )
    rl_window = (
        rate_limit_window_seconds
        if rate_limit_window_seconds is not None
        else _env_int("RATE_LIMIT_WINDOW_SECONDS", DEFAULT_RATE_LIMIT_WINDOW_SECONDS, minimum=1)
    )
    trust_proxy = (
        trust_proxy_headers
        if trust_proxy_headers is not None
        else _env_bool("TRUST_PROXY_HEADERS", False)
    )
    should_preload = (
        preload_model
        if preload_model is not None
        else _env_bool("PRELOAD_MODEL", False)
    )

    rate_limiter = SlidingWindowRateLimiter(
        max_requests=rl_requests,
        window_seconds=rl_window,
    )

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        if should_preload:
            engine.resources()
        yield

    api = FastAPI(
        title="Eagles Wing ML Recommendation API",
        version="1.0.0",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=lifespan,
    )

    api.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type"],
    )
    api.add_middleware(RequestSizeLimitMiddleware, max_bytes=max_bytes)

    @api.exception_handler(RequestValidationError)
    async def validation_exception_handler(_request: Request, exc: RequestValidationError):
        errors = exc.errors()
        first = errors[0] if errors else {}
        err_type = first.get("type", "")
        if err_type == "json_invalid":
            message = "invalid JSON payload"
        elif err_type == "model_attributes_type" or first.get("loc") == ("body",):
            message = "JSON object required"
        else:
            field = ".".join(str(part) for part in first.get("loc", ()) if part != "body")
            msg = first.get("msg", "invalid request payload")
            message = f"{field}: {msg}" if field else msg
        return JSONResponse({"error": message}, status_code=400)

    @api.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "service": SERVICE_NAME}

    @api.get("/ready")
    def ready() -> JSONResponse:
        try:
            payload = check_artifacts_ready()
            return JSONResponse(payload, status_code=200)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            return JSONResponse(
                {"status": "not_ready", "service": SERVICE_NAME, "error": str(exc)},
                status_code=503,
            )

    @api.post("/recommend")
    def recommend_endpoint(payload: RecommendRequest, request: Request) -> JSONResponse:
        client = _client_ip(request, trust_proxy)
        allowed, remaining, retry_after = rate_limiter.check(client)
        headers = {
            "X-RateLimit-Limit": str(rate_limiter.max_requests),
            "X-RateLimit-Remaining": str(remaining),
        }
        if not allowed:
            headers["Retry-After"] = str(retry_after)
            return JSONResponse(
                {"error": "rate limit exceeded"},
                status_code=429,
                headers=headers,
            )

        try:
            result = engine.recommend(payload.text, payload.top_k)
            return JSONResponse(result, status_code=200, headers=headers)
        except ValueError as exc:
            return JSONResponse({"error": str(exc)}, status_code=400, headers=headers)
        except Exception:
            return JSONResponse(
                {"error": "recommendation service unavailable"},
                status_code=503,
                headers=headers,
            )

    return api


app = create_app()
