"""Example usage of the BrowserStation SDK."""

from browserstation import BrowserStation

# Initialize the client
client = BrowserStation(
    api_key="your-api-key",  # Optional if BROWSERSTATION_API_KEY is set
    base_url="http://localhost:8050",  # Optional, defaults to localhost
)

# Check health
health = client.health()
print(f"Status: {health['status']}")

# Create a browser
browser = client.create_browser()
print(f"Created browser: {browser.browser_id}")
print(f"WebSocket URL: {browser.websocket_url}")

# Navigate to a URL (synchronous)
browser.sync_goto("https://example.com")

# Take a screenshot
screenshot = browser.sync_screenshot()
with open("screenshot.png", "wb") as f:
    f.write(screenshot)

# Evaluate JavaScript
title = browser.sync_evaluate("document.title")
print(f"Page title: {title}")

# List all browsers
browsers = client.list_browsers()
print(f"Total browsers: {len(browsers)}")

# Delete the browser
browser.delete()
print("Browser deleted")

# Or use async interface
import asyncio


async def main():
    browser = client.create_browser()

    # Connect to browser WebSocket
    ws = await browser.connect()

    # Send custom CDP commands
    await browser.goto("https://github.com")

    # Get page title
    title = await browser.evaluate("document.title")
    print(f"Title: {title}")

    # Clean up
    browser.delete()


asyncio.run(main())
