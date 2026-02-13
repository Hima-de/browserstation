"""BrowserStation client for managing browser instances."""

import os
import httpx
from typing import Optional
from .browser import Browser


class BrowserStation:
    """Main client for BrowserStation service."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: str = None,
        timeout: float = 30.0,
    ):
        """
        Initialize BrowserStation client.

        Args:
            api_key: API key for authentication (defaults to BROWSERSTATION_API_KEY env var)
            base_url: Base URL of the BrowserStation API (defaults to http://localhost:8050)
            timeout: Request timeout in seconds
        """
        self.api_key = api_key or os.getenv("BROWSERSTATION_API_KEY")
        self.base_url = base_url or os.getenv(
            "BROWSERSTATION_API_URL", "http://localhost:8050"
        )
        self.timeout = timeout
        self._headers = {}
        if self.api_key:
            self._headers["X-API-Key"] = self.api_key

    def _get_client(self) -> httpx.Client:
        """Get HTTP client with headers."""
        return httpx.Client(
            base_url=self.base_url,
            headers=self._headers,
            timeout=self.timeout,
        )

    def health(self) -> dict:
        """Check API health status."""
        with self._get_client() as client:
            response = client.get("/")
            response.raise_for_status()
            return response.json()

    def create_browser(self) -> Browser:
        """
        Create a new browser instance.

        Returns:
            Browser: The created browser instance
        """
        with self._get_client() as client:
            response = client.post("/browsers")
            response.raise_for_status()
            data = response.json()
            return Browser(
                browser_id=data["browser_id"],
                proxy_url=data["proxy_url"],
                client=self,
            )

    def list_browsers(self) -> list[dict]:
        """
        List all browser instances.

        Returns:
            List of browser info dictionaries
        """
        with self._get_client() as client:
            response = client.get("/browsers")
            response.raise_for_status()
            return response.json()["browsers"]

    def get_browser(self, browser_id: str) -> dict:
        """
        Get browser details.

        Args:
            browser_id: UUID of the browser

        Returns:
            Browser info dictionary
        """
        with self._get_client() as client:
            response = client.get(f"/browsers/{browser_id}")
            response.raise_for_status()
            return response.json()

    def delete_browser(self, browser_id: str) -> dict:
        """
        Delete a browser instance.

        Args:
            browser_id: UUID of the browser to delete

        Returns:
            Deletion status dictionary
        """
        with self._get_client() as client:
            response = client.delete(f"/browsers/{browser_id}")
            response.raise_for_status()
            return response.json()

    def get_websocket_url(self, browser_id: str, path: str = "devtools/browser") -> str:
        """
        Get WebSocket URL for a browser.

        Args:
            browser_id: UUID of the browser
            path: WebSocket path (default: devtools/browser)

        Returns:
            WebSocket URL
        """
        return f"{self.base_url}/ws/browsers/{browser_id}/{path}"
