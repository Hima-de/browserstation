"""Example: Using BrowserAgent for web automation."""

import asyncio
from browserstation import BrowserAgent


async def main():
    # Initialize the agent with your API key
    agent = BrowserAgent(
        api_key="your-api-key",
        base_url="http://localhost:8050",
    )

    # Start browser session
    await agent.start()
    print("Browser started")

    # Navigate to a URL
    await agent.goto("https://github.com")
    print(f"Current URL: {await agent.get_url()}")
    print(f"Page title: {await agent.get_title()}")

    # Get all links
    links = await agent.get_links()
    print(f"Found {len(links)} links")
    for link in links[:5]:
        print(f"  - {link['text'][:50]}: {link['href']}")

    # Take a screenshot
    await agent.screenshot("github.png")
    print("Screenshot saved to github.png")

    # Get page content
    content = await agent.get_all_text()
    print(f"Page has {len(content)} characters of text")

    # Close browser
    await agent.close()
    print("Browser closed")


# Synchronous version
def sync_main():
    agent = BrowserAgent(
        api_key="your-api-key",
        base_url="http://localhost:8050",
    )

    # Start browser
    asyncio.run(agent.start())

    # Navigate
    agent.sync_goto("https://example.com")
    print(f"Title: {agent.sync_evaluate('document.title')}")

    # Screenshot
    agent.sync_screenshot("example.png")

    # Close
    agent.sync_close()


if __name__ == "__main__":
    asyncio.run(main())
