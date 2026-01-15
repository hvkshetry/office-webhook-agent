"""Async Microsoft Graph API client."""

import logging
from typing import Dict, Any, Optional

import httpx

from .auth import get_access_token, refresh_token, clear_token_cache
from .retry import retry_with_backoff

logger = logging.getLogger(__name__)


class GraphClient:
    """Async Microsoft Graph API client with automatic token management."""

    BASE_URL = "https://graph.microsoft.com/v1.0"

    def __init__(self):
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create the HTTP client with current access token."""
        access_token = await get_access_token()

        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self.BASE_URL,
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json",
                },
                timeout=30.0,
            )
        else:
            # Update authorization header in case token changed
            self._client.headers["Authorization"] = f"Bearer {access_token}"

        return self._client

    async def _handle_auth_error(self):
        """Handle authentication errors by refreshing token."""
        logger.info("Refreshing access token due to auth error")
        clear_token_cache()
        await refresh_token()

    @retry_with_backoff(max_retries=3, retry_codes={429, 503, 504})
    async def get(
        self,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Any:
        """
        Make a GET request to the Graph API.

        Args:
            path: API path (without base URL)
            params: Query parameters
            headers: Additional headers

        Returns:
            JSON response or raw content based on content type
        """
        client = await self._get_client()

        # Ensure path starts with /
        if not path.startswith("/"):
            path = f"/{path}"

        try:
            response = await client.get(path, params=params, headers=headers)
            response.raise_for_status()
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 401:
                await self._handle_auth_error()
                # Retry with new token
                client = await self._get_client()
                response = await client.get(path, params=params, headers=headers)
                response.raise_for_status()
            else:
                raise

        # Return appropriate type based on content type
        content_type = response.headers.get("content-type", "")
        if "application/json" in content_type:
            return response.json()
        return response.text

    @retry_with_backoff(max_retries=3, retry_codes={429, 503, 504})
    async def post(
        self,
        path: str,
        data: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Any:
        """Make a POST request to the Graph API."""
        client = await self._get_client()

        if not path.startswith("/"):
            path = f"/{path}"

        try:
            response = await client.post(path, json=data, headers=headers)
            response.raise_for_status()
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 401:
                await self._handle_auth_error()
                client = await self._get_client()
                response = await client.post(path, json=data, headers=headers)
                response.raise_for_status()
            else:
                raise

        if response.content:
            content_type = response.headers.get("content-type", "")
            if "application/json" in content_type:
                return response.json()
        return None

    @retry_with_backoff(max_retries=3, retry_codes={429, 503, 504})
    async def patch(
        self,
        path: str,
        data: Dict[str, Any],
        headers: Optional[Dict[str, str]] = None,
    ) -> Any:
        """Make a PATCH request to the Graph API."""
        client = await self._get_client()

        if not path.startswith("/"):
            path = f"/{path}"

        try:
            response = await client.patch(path, json=data, headers=headers)
            response.raise_for_status()
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 401:
                await self._handle_auth_error()
                client = await self._get_client()
                response = await client.patch(path, json=data, headers=headers)
                response.raise_for_status()
            else:
                raise

        if response.content:
            content_type = response.headers.get("content-type", "")
            if "application/json" in content_type:
                return response.json()
        return None

    @retry_with_backoff(max_retries=3, retry_codes={429, 503, 504})
    async def delete(
        self,
        path: str,
        headers: Optional[Dict[str, str]] = None,
    ) -> bool:
        """Make a DELETE request to the Graph API."""
        client = await self._get_client()

        if not path.startswith("/"):
            path = f"/{path}"

        try:
            response = await client.delete(path, headers=headers)
            response.raise_for_status()
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 401:
                await self._handle_auth_error()
                client = await self._get_client()
                response = await client.delete(path, headers=headers)
                response.raise_for_status()
            else:
                raise

        return True

    async def close(self):
        """Close the HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None


# Singleton instance
_graph_client: Optional[GraphClient] = None


async def get_graph_client() -> GraphClient:
    """Get the singleton GraphClient instance."""
    global _graph_client
    if _graph_client is None:
        _graph_client = GraphClient()
    return _graph_client
