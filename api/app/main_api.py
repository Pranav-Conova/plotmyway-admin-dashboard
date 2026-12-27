"""Asks the main app to do things that need the payment company's keys, which only it has.
It records each action in admin_actions itself."""

import hashlib
import hmac
import json
import time

import httpx
from fastapi import HTTPException

from app.config import get_settings

PREFIX = "/api/internal/billing"
UNREACHABLE = "The main app didn't answer. Check the payment before trying again."


def signature(secret: str, method: str, path: str, timestamp: str, admin: str, body: bytes) -> str:
    """Keep in step with Itinerary-builder-BE app/routers/internal_billing.py."""
    message = "\n".join((method, path, timestamp, admin, "")).encode() + body
    return hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()


async def post(
    path: str,
    admin: str,
    body: dict | None = None,
    *,
    transport: httpx.AsyncBaseTransport | None = None,
) -> None:
    settings = get_settings()
    if not settings.admin_api_secret:
        raise HTTPException(503, "Set ADMIN_API_SECRET here and in the main app first.")
    path, content = PREFIX + path, json.dumps(body or {}).encode()
    timestamp = str(int(time.time()))
    headers = {
        "Content-Type": "application/json",
        "X-Requested-With": "fetch",
        "X-Admin-Email": admin,
        "X-Admin-Timestamp": timestamp,
        "X-Admin-Signature": signature(
            settings.admin_api_secret, "POST", path, timestamp, admin, content
        ),
    }
    try:
        async with httpx.AsyncClient(
            base_url=settings.main_api_url, timeout=30, transport=transport
        ) as client:
            res = await client.post(path, content=content, headers=headers)
    except httpx.HTTPError:
        raise HTTPException(502, UNREACHABLE) from None
    if res.is_success:
        return
    try:
        detail = res.json()["detail"]
    except (ValueError, KeyError, TypeError):
        detail = None
    if res.status_code == 401:
        raise HTTPException(502, "ADMIN_API_SECRET isn't the same here and in the main app.")
    raise HTTPException(
        res.status_code if res.status_code < 500 else 502,
        detail if isinstance(detail, str) else UNREACHABLE,
    )
