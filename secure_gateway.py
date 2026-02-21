"""
secure_gateway.py
-----------------
Local-first security gateway for the llama.cpp OpenAI-compatible server.

Features:
- API key authentication
- In-memory rate limiting
- Input/output guardrails
- Request forwarding to local model server
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import os
import time
from collections import defaultdict, deque
from typing import Any

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, Response
from starlette.middleware.base import BaseHTTPMiddleware

load_dotenv()

logger = logging.getLogger("secure_gateway")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

MODEL_BASE_URL = os.getenv("MODEL_BASE_URL", "http://127.0.0.1:8000/v1").rstrip("/")
GATEWAY_API_KEYS = {
    key.strip() for key in os.getenv("GATEWAY_API_KEYS", "").split(",") if key.strip()
}
RATE_LIMIT_PER_MINUTE = int(os.getenv("GATEWAY_RATE_LIMIT_PER_MINUTE", "60"))
MAX_INPUT_CHARS = int(os.getenv("GATEWAY_MAX_INPUT_CHARS", "12000"))
MAX_OUTPUT_TOKENS = int(os.getenv("GATEWAY_MAX_OUTPUT_TOKENS", "1024"))
REQUEST_TIMEOUT_SECONDS = float(os.getenv("GATEWAY_REQUEST_TIMEOUT_SECONDS", "120"))


class SlidingWindowLimiter:
    """Simple per-key sliding window limiter."""

    def __init__(self, max_requests: int, window_seconds: int = 60) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = asyncio.Lock()

    async def allow(self, key: str) -> tuple[bool, int]:
        now = time.monotonic()
        async with self._lock:
            bucket = self.hits[key]
            while bucket and now - bucket[0] > self.window_seconds:
                bucket.popleft()

            if len(bucket) >= self.max_requests:
                retry_after = max(1, int(self.window_seconds - (now - bucket[0])))
                return False, retry_after

            bucket.append(now)
            return True, 0


def _extract_api_key(request: Request) -> str | None:
    header_key = request.headers.get("x-api-key")
    if header_key:
        return header_key.strip()

    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()

    return None


def _request_identity(request: Request, api_key: str) -> str:
    key_hash = hashlib.sha256(api_key.encode("utf-8")).hexdigest()[:12]
    client = request.client.host if request.client else "unknown"
    return f"{client}:{key_hash}"


def _estimate_input_chars(messages: list[Any]) -> int:
    total = 0
    for message in messages:
        if not isinstance(message, dict):
            continue
        content = message.get("content", "")
        if isinstance(content, str):
            total += len(content)
        elif isinstance(content, list):
            for part in content:
                if isinstance(part, dict):
                    text = part.get("text")
                    if isinstance(text, str):
                        total += len(text)
                elif isinstance(part, str):
                    total += len(part)
    return total


class AuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if request.url.path in {"/health", "/healthz"}:
            return await call_next(request)

        api_key = _extract_api_key(request)
        if not api_key or api_key not in GATEWAY_API_KEYS:
            return JSONResponse(
                status_code=401,
                content={"error": "Unauthorized. Provide a valid API key."},
            )

        request.state.api_key = api_key
        return await call_next(request)


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: FastAPI, limiter: SlidingWindowLimiter) -> None:
        super().__init__(app)
        self.limiter = limiter

    async def dispatch(self, request: Request, call_next):
        if request.url.path in {"/health", "/healthz"}:
            return await call_next(request)

        api_key = getattr(request.state, "api_key", None)
        if not api_key:
            return JSONResponse(status_code=401, content={"error": "Unauthorized."})

        identity = _request_identity(request, api_key)
        allowed, retry_after = await self.limiter.allow(identity)
        if not allowed:
            return JSONResponse(
                status_code=429,
                headers={"Retry-After": str(retry_after)},
                content={"error": "Rate limit exceeded. Try again later."},
            )
        return await call_next(request)


app = FastAPI(title="Local Model Secure Gateway", version="1.0.0")
app.add_middleware(AuthMiddleware)
app.add_middleware(RateLimitMiddleware, limiter=SlidingWindowLimiter(RATE_LIMIT_PER_MINUTE))


@app.on_event("startup")
async def _startup_checks() -> None:
    if not GATEWAY_API_KEYS:
        raise RuntimeError(
            "GATEWAY_API_KEYS is empty. Set one or more keys in .env "
            "(comma-separated) before starting the gateway."
        )

    logger.info(
        "Secure gateway started. model_base_url=%s rate_limit_per_minute=%d",
        MODEL_BASE_URL,
        RATE_LIMIT_PER_MINUTE,
    )

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(f"{MODEL_BASE_URL}/models")
            if resp.status_code == 200:
                logger.info("Model backend is reachable.")
            else:
                logger.warning("Model backend returned %s for /models.", resp.status_code)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Could not reach model backend at startup: %s", exc)


@app.get("/health")
@app.get("/healthz")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/v1/models")
async def list_models() -> Response:
    try:
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS) as client:
            upstream = await client.get(f"{MODEL_BASE_URL}/models")
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Upstream unavailable: {exc}") from exc

    return Response(
        content=upstream.content,
        status_code=upstream.status_code,
        media_type=upstream.headers.get("content-type", "application/json"),
    )


@app.post("/v1/chat/completions")
async def chat_completions(request: Request) -> Response:
    try:
        payload = await request.json()
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=f"Invalid JSON: {exc}") from exc

    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Request body must be a JSON object.")

    messages = payload.get("messages")
    if not isinstance(messages, list) or not messages:
        raise HTTPException(status_code=400, detail="`messages` must be a non-empty list.")

    input_chars = _estimate_input_chars(messages)
    if input_chars > MAX_INPUT_CHARS:
        raise HTTPException(
            status_code=413,
            detail=f"Input too large ({input_chars} chars). Limit is {MAX_INPUT_CHARS}.",
        )

    if payload.get("stream") is True:
        raise HTTPException(status_code=400, detail="Streaming is disabled on this gateway.")

    for field in ("max_tokens", "max_completion_tokens"):
        if field in payload:
            if not isinstance(payload[field], int) or payload[field] <= 0:
                raise HTTPException(status_code=400, detail=f"`{field}` must be a positive integer.")
            if payload[field] > MAX_OUTPUT_TOKENS:
                payload[field] = MAX_OUTPUT_TOKENS

    if "max_tokens" not in payload and "max_completion_tokens" not in payload:
        payload["max_tokens"] = MAX_OUTPUT_TOKENS

    try:
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS) as client:
            upstream = await client.post(
                f"{MODEL_BASE_URL}/chat/completions",
                json=payload,
            )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Upstream request failed: {exc}") from exc

    return Response(
        content=upstream.content,
        status_code=upstream.status_code,
        media_type=upstream.headers.get("content-type", "application/json"),
    )
