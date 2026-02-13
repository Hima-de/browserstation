"""Browser instance wrapper for BrowserStation."""

import asyncio
import websockets
from typing import Optional, Any, TYPE_CHECKING
import json

if TYPE_CHECKING:
    from .client import BrowserStation


class Browser:
    """Represents a browser instance managed by BrowserStation."""

    def __init__(self, browser_id: str, proxy_url: str, client: "BrowserStation"):
        """
        Initialize Browser instance.

        Args:
            browser_id: Unique identifier for this browser
            proxy_url: WebSocket proxy URL path
            client: Parent BrowserStation client
        """
        self.browser_id = browser_id
        self.proxy_url = proxy_url
        self._client = client

    def __repr__(self) -> str:
        return f"Browser(id={self.browser_id})"

    @property
    def websocket_url(self) -> str:
        """Get the WebSocket URL for this browser."""
        return self._client.get_websocket_url(self.browser_id)

    def get_info(self) -> dict:
        """Get browser details."""
        return self._client.get_browser(self.browser_id)

    def delete(self) -> dict:
        """Delete this browser instance."""
        return self._client.delete_browser(self.browser_id)

    async def connect(self):
        """
        Connect to the browser's WebSocket.

        Returns:
            WebSocket connection
        """
        ws_url = self.websocket_url.replace("http", "ws")
        headers = {}
        if self._client.api_key:
            headers["X-API-Key"] = self._client.api_key
        return await websockets.connect(ws_url, additional_headers=headers)

    async def send_command(self, command: dict) -> dict:
        """
        Send a CDP command to the browser.

        Args:
            command: CDP command dictionary

        Returns:
            CDP response dictionary
        """
        async with await self.connect() as ws:
            await ws.send(json.dumps(command))
            response = await ws.recv()
            return json.loads(response)

    async def evaluate(self, script: str, *args) -> Any:
        """
        Evaluate JavaScript in the browser context.

        Args:
            script: JavaScript code to execute
            *args: Additional arguments to pass to the script (accessible via arguments array)

        Returns:
            Result of the script execution
        """
        if args:
            js_args = ", ".join([repr(arg) for arg in args])
            script = f"(function() {{ return (({script})({js_args})); }})()"

        command = {
            "id": 1,
            "method": "Runtime.evaluate",
            "params": {
                "expression": script,
                "returnByValue": True,
            },
        }
        result = await self.send_command(command)
        if "result" in result and "result" in result["result"]:
            return result["result"]["result"]["value"]
        return result

    async def screenshot(self, format: str = "png") -> bytes:
        """
        Take a screenshot of the current page.

        Args:
            format: Image format (png or jpeg)

        Returns:
            Image data as bytes
        """
        command = {
            "id": 1,
            "method": "Page.captureScreenshot",
            "params": {"format": format},
        }
        result = await self.send_command(command)
        import base64

        return base64.b64decode(result["result"]["data"])

    async def goto(self, url: str) -> dict:
        """
        Navigate to a URL.

        Args:
            url: URL to navigate to

        Returns:
            Navigation result
        """
        command = {
            "id": 1,
            "method": "Page.navigate",
            "params": {"url": url},
        }
        return await self.send_command(command)

    async def reload(self) -> dict:
        """
        Reload the current page.

        Returns:
            Reload result
        """
        command = {
            "id": 1,
            "method": "Page.reload",
            "params": {},
        }
        return await self.send_command(command)

    def sync_evaluate(self, script: str) -> Any:
        """Synchronous version of evaluate."""
        return asyncio.run(self.evaluate(script))

    def sync_screenshot(self, format: str = "png") -> bytes:
        """Synchronous version of screenshot."""
        return asyncio.run(self.screenshot(format))

    def sync_goto(self, url: str) -> dict:
        """Synchronous version of goto."""
        return asyncio.run(self.goto(url))
