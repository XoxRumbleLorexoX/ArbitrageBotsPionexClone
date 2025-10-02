"""API security helpers including API key enforcement."""
from __future__ import annotations

import os

from fastapi import Depends, Header, HTTPException, Request, status


API_KEY = os.getenv("API_KEY")
API_KEY_NAME = "X-API-Key"


async def require_api_key(x_api_key: str | None = Header(default=None)) -> None:
    """Validate the provided API key if one is configured."""

    if API_KEY:
        if not x_api_key or x_api_key != API_KEY:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or missing API key",
            )


def rate_limit_identifier(request: Request) -> str:
    """Return identifier for rate limiting (ip or api key)."""

    if API_KEY:
        api_key = request.headers.get(API_KEY_NAME)
        if api_key:
            return f"api-key:{api_key}"
    client = request.client
    return f"ip:{client.host if client else 'unknown'}"
