"""Microsoft Graph API authentication - reuses office-mcp tokens with auto-refresh."""

import json
import logging
from pathlib import Path
from datetime import datetime, timezone, timedelta
from typing import Optional
import httpx

from ..config import settings

logger = logging.getLogger(__name__)

# Cache for access token
_cached_token: Optional[str] = None
_token_expiry: Optional[datetime] = None

# Microsoft OAuth endpoints (tenant from settings)
def get_token_url() -> str:
    """Get the token URL for the configured tenant."""
    tenant = settings.GRAPH_TENANT_ID or "common"
    return f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token"


async def get_access_token() -> str:
    """
    Get access token from office-mcp token file.

    Automatically refreshes if token is expired or expiring soon.
    """
    global _cached_token, _token_expiry

    # Check if cached token is still valid (with 5 min buffer)
    if _cached_token and _token_expiry:
        now = datetime.now(timezone.utc)
        buffer = timedelta(minutes=5)
        if _token_expiry - buffer > now:
            return _cached_token

    # Load token from office-mcp token file
    token_path = settings.GRAPH_TOKEN_PATH
    if not token_path.exists():
        raise RuntimeError(
            f"Token file not found at {token_path}. "
            "Please authenticate with office-mcp first using the 'authenticate' tool."
        )

    try:
        with open(token_path, "r") as f:
            token_data = json.load(f)
    except json.JSONDecodeError as e:
        raise RuntimeError(f"Invalid token file format: {e}")

    # Check if token needs refresh
    expires_at = token_data.get("expires_at", 0)
    now_ts = datetime.now(timezone.utc).timestamp()

    # If expires_at is in milliseconds, convert to seconds
    if expires_at > 1e12:
        expires_at = expires_at / 1000

    # Refresh if expired or expiring within 5 minutes
    if expires_at and (expires_at - 300) < now_ts:
        logger.info("Token expired or expiring soon, refreshing...")
        token_data = await _refresh_token_with_msal(token_data)

    access_token = token_data.get("accessToken") or token_data.get("access_token")
    if not access_token:
        raise RuntimeError("No access token found in token file")

    # Parse expiry time
    expires_at = token_data.get("expires_at", 0)
    if expires_at:
        if expires_at > 1e12:
            expires_at = expires_at / 1000
        _token_expiry = datetime.fromtimestamp(expires_at, tz=timezone.utc)
    else:
        _token_expiry = None

    _cached_token = access_token
    logger.info("Loaded access token from office-mcp token file")
    return access_token


async def _refresh_token_with_msal(token_data: dict) -> dict:
    """
    Refresh the access token using the refresh token.

    Updates the token file with new tokens.
    Matches office-mcp's auto-refresh.js approach.
    """
    refresh_token = token_data.get("refresh_token")
    if not refresh_token:
        raise RuntimeError("No refresh token available. Please re-authenticate with office-mcp.")

    client_id = settings.GRAPH_CLIENT_ID
    client_secret = settings.GRAPH_CLIENT_SECRET
    if not client_id or not client_secret:
        raise RuntimeError("GRAPH_CLIENT_ID and GRAPH_CLIENT_SECRET must be configured")

    # Request new tokens (matching office-mcp approach)
    async with httpx.AsyncClient() as client:
        response = await client.post(
            get_token_url(),
            data={
                "client_id": client_id,
                "client_secret": client_secret,
                "grant_type": "refresh_token",
                "refresh_token": refresh_token,
            },
        )

        if response.status_code != 200:
            error_detail = response.text[:500]
            logger.error(f"Token refresh failed: {response.status_code} - {error_detail}")
            raise RuntimeError(f"Token refresh failed: {response.status_code}")

        new_tokens = response.json()

    # Calculate expiry timestamp (milliseconds, like office-mcp)
    expires_in = new_tokens.get("expires_in", 3600)
    expires_at = int((datetime.now(timezone.utc).timestamp() + expires_in) * 1000)

    # Update token data
    new_tokens["expires_at"] = expires_at
    new_tokens["accessToken"] = new_tokens.get("access_token")  # Keep both formats

    # Preserve refresh_token if Microsoft didn't return a new one
    if not new_tokens.get("refresh_token"):
        new_tokens["refresh_token"] = refresh_token

    # Atomic save (temp file + rename, like office-mcp)
    token_path = settings.GRAPH_TOKEN_PATH
    temp_path = Path(str(token_path) + ".tmp")
    try:
        with open(temp_path, "w") as f:
            json.dump(new_tokens, f, indent=2)
        temp_path.rename(token_path)
        logger.info(f"Token refreshed successfully, expires at: {datetime.fromtimestamp(expires_at/1000, tz=timezone.utc)}")
    except Exception as e:
        logger.warning(f"Could not save refreshed token: {e}")
        # Clean up temp file if it exists
        if temp_path.exists():
            temp_path.unlink()

    return new_tokens


async def refresh_token() -> str:
    """Force refresh the access token."""
    global _cached_token, _token_expiry

    # Clear cache to force reload and refresh
    _cached_token = None
    _token_expiry = None

    return await get_access_token()


def clear_token_cache():
    """Clear the cached token to force reload."""
    global _cached_token, _token_expiry
    _cached_token = None
    _token_expiry = None
