"""Utility to verify Coinbase Advanced Trade API credentials."""
from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import os
import time

import requests
from dotenv import load_dotenv

BASE_URL = "https://api.coinbase.com"
ACCOUNTS_PATH = "/api/v3/brokerage/accounts"


def _decode_secret(secret: str) -> bytes:
    """Decode the Coinbase secret, tolerating missing padding/url-safe encoding."""
    normalized = secret.strip().replace('-', '+').replace('_', '/')
    padding = len(normalized) % 4
    if padding:
        normalized += '=' * (4 - padding)
    try:
        return base64.b64decode(normalized)
    except binascii.Error as exc:  # pragma: no cover - depends on user input
        raise SystemExit(
            "COINBASE_API_SECRET is not valid base64; copy it exactly as provided by Coinbase"
        ) from exc


def sign_request(method: str, path: str, body: str, timestamp: str, secret: str) -> str:
    """Create the Coinbase Advanced Trade signature."""
    message = f"{timestamp}{method.upper()}{path}{body}".encode()
    decoded_secret = _decode_secret(secret)
    digest = hmac.new(decoded_secret, message, hashlib.sha256).digest()
    return base64.b64encode(digest).decode()


def check_coinbase_keys() -> None:
    """Check whether the API keys in the environment authenticate successfully."""
    load_dotenv()

    api_key = os.getenv("COINBASE_API_KEY")
    api_secret = os.getenv("COINBASE_API_SECRET")
    passphrase = os.getenv("COINBASE_API_PASSPHRASE", "")

    if not api_key or not api_secret:
        raise SystemExit("COINBASE_API_KEY or COINBASE_API_SECRET missing from environment")

    method = "GET"
    path = ACCOUNTS_PATH
    body = ""
    timestamp = str(int(time.time()))

    signature = sign_request(method, path, body, timestamp, api_secret)

    headers = {
        "CB-ACCESS-KEY": api_key,
        "CB-ACCESS-SIGN": signature,
        "CB-ACCESS-TIMESTAMP": timestamp,
        "Content-Type": "application/json",
    }
    if passphrase:
        headers["CB-ACCESS-PASSPHRASE"] = passphrase

    response = requests.get(f"{BASE_URL}{path}", headers=headers, timeout=10)

    if response.status_code == 200:
        data = response.json()
        accounts = data.get("accounts", [])
        print(f"✅ Keys validated: {len(accounts)} account(s) returned.")
    elif response.status_code in (401, 403):
        print("❌ Authentication failed. Check API key, secret, and passphrase permissions.")
        print("Response:", response.text)
    else:
        print(f"⚠️ Unexpected status {response.status_code}")
        print("Response:", response.text)


if __name__ == "__main__":
    check_coinbase_keys()
