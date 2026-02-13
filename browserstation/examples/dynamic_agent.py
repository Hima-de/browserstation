"""Example: Using dynamic BrowserAgent for intelligent web automation."""

import asyncio
from browserstation import BrowserAgent


async def main():
    """Example demonstrating dynamic browser interaction."""

    # Initialize the agent
    agent = BrowserAgent(
        api_key="your-api-key",
        base_url="http://localhost:8050",
    )

    # Start browser session
    await agent.start()
    print("Browser started")

    # Navigate to a website
    await agent.goto("https://github.com/login")
    print(f"URL: {await agent.get_url()}")
    print(f"Title: {await agent.get_title()}")

    # Analyze the page structure dynamically
    print("\n--- Page Analysis ---")
    analysis = await agent.analyze_page()
    print(analysis)

    # Get structured page data
    structure = await agent.get_page_structure()
    print(f"\nFound {len(structure.get('inputs', []))} input fields")
    print(f"Found {len(structure.get('buttons', []))} buttons/links")

    # Dynamic interactions - find elements by description
    print("\n--- Dynamic Interactions ---")

    # Type into a field by label (no need for CSS selectors)
    success = await agent.type_by_label("Username", "myusername")
    print(f"Type by label 'Username': {success}")

    # Type into password field
    success = await agent.type_by_label("Password", "mypassword")
    print(f"Type by label 'Password': {success}")

    # Click a button by description
    success = await agent.click_by_description("sign in")
    print(f"Click 'sign in' button: {success}")

    # Wait for navigation
    await agent.wait_for_content("Sign out", timeout=10)
    print("Successfully logged in!")

    # Take screenshot
    await agent.screenshot("logged_in.png")
    print("Screenshot saved")

    # Get form data
    cookies = await agent.get_cookies()
    print(f"Cookies: {len(cookies)} items")

    # Close browser
    await agent.close()
    print("Browser closed")


async def search_example():
    """Example: Search on a website without knowing selectors."""

    agent = BrowserAgent(api_key="your-api-key")
    await agent.start()

    # Go to Google
    await agent.goto("https://www.google.com")

    # Type in search box (finds it automatically)
    await agent.type_by_label("Search", "BrowserStation open source")

    # Press Enter to search
    await agent.press_key("Enter")

    # Wait for results
    await agent.wait_for_content("BrowserStation", timeout=5)

    # Get the first link
    links = await agent.get_links()
    print(f"First result: {links[0] if links else 'None'}")

    # Click the first result
    await agent.click_text("BrowserStation")

    await agent.close()


async def form_example():
    """Example: Fill out a form dynamically."""

    agent = BrowserAgent(api_key="your-api-key")
    await agent.start()

    # Navigate to a form
    await agent.goto("https://example.com/form")

    # Analyze available fields
    structure = await agent.get_page_structure()

    # Fill each input dynamically
    for inp in structure.get("inputs", []):
        field_name = inp.get("name", inp.get("placeholder", ""))
        if "name" in field_name.lower():
            await agent.type_by_label(field_name, "John Doe")
        elif "email" in field_name.lower():
            await agent.type_by_label(field_name, "john@example.com")
        elif "phone" in field_name.lower():
            await agent.type_by_label(field_name, "1234567890")

    # Submit the form
    await agent.submit_form("submit")

    await agent.close()


def sync_example():
    """Synchronous usage example."""

    agent = BrowserAgent(api_key="your-api-key")
    asyncio.run(agent.start())

    # Simple one-liner navigation
    asyncio.run(agent.goto("https://example.com"))

    # Get page info without async
    print(f"Title: {agent.sync_get_title()}")
    print(f"URL: {agent.sync_get_url()}")

    # Analyze page
    print(agent.sync_analyze_page())

    asyncio.run(agent.close())


if __name__ == "__main__":
    asyncio.run(main())
