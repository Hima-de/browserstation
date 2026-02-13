"""Browser agent for AI integration."""

import asyncio
from typing import Optional, Any
import json
import re
from .browser import Browser
from .client import BrowserStation


class BrowserAgent:
    """AI agent for browser automation using BrowserStation."""

    def __init__(
        self,
        api_key: str,
        base_url: str = "http://localhost:8050",
        headless: bool = True,
        viewport_width: int = 1920,
        viewport_height: int = 1080,
    ):
        """
        Initialize browser agent.

        Args:
            api_key: BrowserStation API key
            base_url: BrowserStation API URL
            headless: Run browser in headless mode
            viewport_width: Browser viewport width
            viewport_height: Browser viewport height
        """
        self.client = BrowserStation(api_key=api_key, base_url=base_url)
        self.headless = headless
        self.viewport_width = viewport_width
        self.viewport_height = viewport_height
        self.browser: Optional[Browser] = None
        self._history: list[dict] = []

    async def start(self) -> str:
        """Start a new browser session."""
        self.browser = self.client.create_browser()
        self._history = []
        return self.browser.browser_id

    async def goto(self, url: str) -> dict:
        """Navigate to a URL."""
        if not self.browser:
            raise RuntimeError("Browser not started. Call start() first.")
        return await self.browser.goto(url)

    async def reload(self) -> dict:
        """Reload the current page."""
        if not self.browser:
            raise RuntimeError("Browser not started. Call start() first.")
        return await self.browser.reload()

    async def evaluate(self, script: str) -> Any:
        """Execute JavaScript in the browser context."""
        if not self.browser:
            raise RuntimeError("Browser not started. Call start() first.")
        return await self.browser.evaluate(script)

    async def screenshot(self, path: Optional[str] = None) -> bytes:
        """Take a screenshot."""
        if not self.browser:
            raise RuntimeError("Browser not started. Call start() first.")
        data = await self.browser.screenshot()
        if path:
            with open(path, "wb") as f:
                f.write(data)
        return data

    async def click(self, selector: str) -> None:
        """Click an element by CSS selector."""
        await self.evaluate(f"""
            document.querySelector('{selector}').click();
        """)

    async def type(self, selector: str, text: str, clear_first: bool = True) -> None:
        """Type text into an input element."""
        if clear_first:
            await self.evaluate(f"""
                document.querySelector('{selector}').value = '';
            """)
        await self.evaluate(f"""
            document.querySelector('{selector}').value = '{text}';
        """)

    async def submit(self, selector: str) -> None:
        """Submit a form."""
        await self.evaluate(f"""
            document.querySelector('{selector}').submit();
        """)

    async def get_text(self, selector: str) -> str:
        """Get text content of an element."""
        result = await self.evaluate(f"""
            document.querySelector('{selector}')?.textContent || '';
        """)
        return result or ""

    async def get_attribute(self, selector: str, attr: str) -> str:
        """Get an attribute value from an element."""
        result = await self.evaluate(f"""
            document.querySelector('{selector}')?.getAttribute('{attr}') || '';
        """)
        return result or ""

    async def wait_for_selector(self, selector: str, timeout: int = 30) -> bool:
        """Wait for an element to appear."""
        import time

        start = time.time()
        while time.time() - start < timeout:
            exists = await self.evaluate(f"""
                document.querySelector('{selector}') !== null;
            """)
            if exists:
                return True
            await asyncio.sleep(0.5)
        return False

    async def get_all_text(self) -> str:
        """Get all visible text on the page."""
        return await self.evaluate("""
            document.body.innerText;
        """)

    async def get_links(self) -> list[dict]:
        """Get all links on the page."""
        return await self.evaluate("""
            Array.from(document.querySelectorAll('a')).map(a => ({
                text: a.innerText,
                href: a.href
            }));
        """)

    async def get_images(self) -> list[dict]:
        """Get all images on the page."""
        return await self.evaluate("""
            Array.from(document.querySelectorAll('img')).map(img => ({
                src: img.src,
                alt: img.alt
            }));
        """)

    async def get_title(self) -> str:
        """Get the page title."""
        return await self.evaluate("document.title")

    async def get_url(self) -> str:
        """Get the current URL."""
        return await self.evaluate("window.location.href")

    async def scroll_down(self, pixels: int = 500) -> None:
        """Scroll down the page."""
        await self.evaluate(f"window.scrollBy(0, {pixels})")

    async def scroll_up(self, pixels: int = 500) -> None:
        """Scroll up the page."""
        await self.evaluate(f"window.scrollBy(0, -{pixels})")

    async def close(self) -> None:
        """Close the browser session."""
        if self.browser:
            self.browser.delete()
            self.browser = None

    async def find_element_by_text(
        self, text: str, element_type: str = "*"
    ) -> Optional[str]:
        """
        Find a CSS selector for an element containing specific text.

        Args:
            text: Text to search for
            element_type: Element type to search (a, button, input, etc.)

        Returns:
            CSS selector or None if not found
        """
        result = await self.evaluate(f"""
            (() => {{
                const elements = document.querySelectorAll('{element_type}');
                for (const el of elements) {{
                    if (el.innerText.includes('{text}') || el.textContent.includes('{text}')) {{
                        // Generate a unique selector
                        if (el.id) return '#' + el.id;
                        if (el.className) return el.className.split(' ').map(c => '.' + c).join('');
                        // Fall back to path
                        let path = [];
                        let current = el;
                        while (current && current !== document.body) {{
                            let selector = current.tagName.toLowerCase();
                            if (current.id) {{
                                selector += '#' + current.id;
                                path.unshift(selector);
                                break;
                            }}
                            if (current.className) {{
                                selector += '.' + current.className.split(' ')[0];
                            }}
                            path.unshift(selector);
                            current = current.parentElement;
                        }}
                        return path.join(' > ');
                    }}
                }}
                return null;
            }})()
        """)
        return result

    async def find_clickable_element(self, description: str) -> Optional[str]:
        """
        Find a clickable element (button, link) that matches the description.

        Args:
            description: Description of what to click (e.g., "submit button", "login link")

        Returns:
            CSS selector or None
        """
        desc_lower = description.lower()

        result = await self.evaluate(
            """
            (() => {
                const keywords = arguments[0].split(' ');
                const selectors = ['button', 'a', 'input[type="submit"]', 'input[type="button"]', '[role="button"]', '[tabindex]'];
                
                for (const sel of selectors) {
                    const elements = document.querySelectorAll(sel);
                    for (const el of elements) {
                        const text = (el.innerText + ' ' + el.value + ' ' + (el.ariaLabel || '') + ' ' + (el.title || '')).toLowerCase();
                        if (keywords.every(k => text.includes(k))) {
                            if (el.id) return '#' + el.id;
                            if (el.className) return el.className.split(' ').map(c => '.' + c).join('');
                            return el.tagName.toLowerCase();
                        }
                    }
                }
                return null;
            })()
        """,
            desc_lower,
        )
        return result

    async def find_input_by_label(self, label_text: str) -> Optional[str]:
        """
        Find an input element by its associated label text.

        Args:
            label_text: Text of the label

        Returns:
            CSS selector or None
        """
        label_lower = label_text.lower()
        result = await self.evaluate(
            """
            (() => {
                const labelText = arguments[0];
                const labels = document.querySelectorAll('label');
                for (const label of labels) {
                    if (label.innerText.toLowerCase().includes(labelText)) {
                        const forAttr = label.getAttribute('for');
                        if (forAttr) return '#' + forAttr;
                        const input = label.querySelector('input, textarea, select');
                        if (input) {
                            if (input.id) return '#' + input.id;
                            if (input.className) return input.className.split(' ').map(c => '.' + c).join('');
                        }
                    }
                }
                // Try placeholder
                const inputs = document.querySelectorAll('input, textarea');
                for (const input of inputs) {
                    if (input.placeholder && input.placeholder.toLowerCase().includes(labelText)) {
                        if (input.id) return '#' + input.id;
                        if (input.className) return input.className.split(' ').map(c => '.' + c).join('');
                    }
                }
                return null;
            })()
        """,
            label_lower,
        )
        return result

    async def get_page_structure(self) -> dict:
        """
        Get a structured representation of the page.

        Returns:
            Dictionary with page info
        """
        result = await self.evaluate("""
            (() => {
                const getVisibleElements = (selector, limit = 20) => {
                    return Array.from(document.querySelectorAll(selector))
                        .filter(el => {
                            const style = window.getComputedStyle(el);
                            return style.display !== 'none' && style.visibility !== 'hidden';
                        })
                        .slice(0, limit)
                        .map(el => ({
                            tag: el.tagName.toLowerCase(),
                            id: el.id || null,
                            classes: el.className ? el.className.split(' ').slice(0, 3) : [],
                            text: el.innerText ? el.innerText.slice(0, 100) : '',
                            type: el.type || null,
                            name: el.name || null,
                            placeholder: el.placeholder || null,
                            href: el.href || null,
                            action: el.action || null,
                        }));
                };
                
                return {
                    title: document.title,
                    url: window.location.href,
                    forms: getVisibleElements('form'),
                    inputs: getVisibleElements('input, textarea, select'),
                    buttons: getVisibleElements('button, a, input[type="submit"]'),
                    links: getVisibleElements('a').slice(0, 15),
                    headings: getVisibleElements('h1, h2, h3, h4, h5, h6'),
                };
            })()
        """)
        return result

    async def analyze_page(self) -> str:
        """
        Get an AI-friendly analysis of the current page.

        Returns:
            Text description of the page
        """
        structure = await self.get_page_structure()

        lines = [
            f"Page: {structure['title']}",
            f"URL: {structure['url']}",
            "",
        ]

        if structure.get("headings"):
            lines.append("Headings:")
            for h in structure["headings"][:5]:
                lines.append(f"  - {h['text']}")
            lines.append("")

        if structure.get("forms"):
            lines.append(f"Forms found: {len(structure['forms'])}")
            for form in structure["forms"][:3]:
                lines.append(f"  - Action: {form.get('action', 'unknown')}")
            lines.append("")

        if structure.get("inputs"):
            lines.append(f"Input fields: {len(structure['inputs'])}")
            for inp in structure["inputs"][:5]:
                inp_type = inp.get("type", "text")
                placeholder = inp.get("placeholder", "")
                name = inp.get("name", "")
                lines.append(f"  - {inp_type}: {placeholder or name or 'unnamed'}")
            lines.append("")

        if structure.get("buttons"):
            lines.append("Buttons/links:")
            for btn in structure["buttons"][:5]:
                lines.append(f"  - {btn['text'][:50] or btn.get('href', 'no text')}")
            lines.append("")

        if structure.get("links"):
            lines.append(f"Total links: {len(structure['links'])}")

        return "\n".join(lines)

    async def click_text(self, text: str) -> bool:
        """
        Click an element containing specific text.

        Args:
            text: Text to search for

        Returns:
            True if clicked, False if not found
        """
        selector = await self.find_element_by_text(text)
        if selector:
            await self.click(selector)
            return True
        return False

    async def click_by_description(self, description: str) -> bool:
        """
        Click an element matching a natural language description.

        Args:
            description: Description like "submit button", "login link"

        Returns:
            True if clicked, False if not found
        """
        selector = await self.find_clickable_element(description)
        if selector:
            await self.click(selector)
            return True
        return False

    async def type_by_label(self, label: str, text: str) -> bool:
        """
        Type into an input field identified by its label.

        Args:
            label: Label text or placeholder
            text: Text to type

        Returns:
            True if typed, False if not found
        """
        selector = await self.find_input_by_label(label)
        if selector:
            await self.type(selector, text)
            return True
        # Fallback: try finding by placeholder
        selector = await self.find_element_by_text(label, "input")
        if selector:
            await self.type(selector, text)
            return True
        return False

    async def submit_form(self, button_description: str = "submit") -> bool:
        """
        Submit a form by clicking a button or pressing Enter.

        Args:
            button_description: Description of submit button

        Returns:
            True if submitted
        """
        # Try to find submit button
        selector = await self.find_clickable_element(button_description)
        if selector:
            await self.click(selector)
            return True

        # Fallback: press Enter in last focused input
        await self.evaluate("document.activeElement?.form?.requestSubmit()")
        return True

    async def wait_for_content(self, text: str, timeout: int = 30) -> bool:
        """
        Wait for specific text to appear on the page.

        Args:
            text: Text to wait for
            timeout: Maximum wait time in seconds

        Returns:
            True if text found, False if timeout
        """
        import time

        start = time.time()
        while time.time() - start < timeout:
            content = await self.get_all_text()
            if text.lower() in content.lower():
                return True
            await asyncio.sleep(0.5)
        return False

    async def scroll_to_text(self, text: str) -> bool:
        """
        Scroll to an element containing specific text.

        Args:
            text: Text to scroll to

        Returns:
            True if found and scrolled
        """
        result = await self.evaluate(f"""
            (() => {{
                const elements = document.querySelectorAll('*');
                for (const el of elements) {{
                    if (el.innerText && el.innerText.includes('{text}')) {{
                        el.scrollIntoView({{behavior: 'smooth', block: 'center'}});
                        return true;
                    }}
                }}
                return false;
            }})()
        """)
        return result

    async def get_element_info(self, selector: str) -> dict:
        """
        Get detailed information about an element.

        Args:
            selector: CSS selector

        Returns:
            Dictionary with element info
        """
        return await self.evaluate(f"""
            (() => {{
                const el = document.querySelector('{selector}');
                if (!el) return null;
                return {{
                    tag: el.tagName.toLowerCase(),
                    id: el.id,
                    classes: el.className ? el.className.split(' ') : [],
                    text: el.innerText,
                    value: el.value,
                    href: el.href,
                    src: el.src,
                    placeholder: el.placeholder,
                    required: el.required,
                    disabled: el.disabled,
                    visible: el.offsetParent !== null,
                }};
            }})()
        """)

    async def get_form_data(self) -> dict:
        """
        Get all form data from the current page.

        Returns:
            Dictionary of form field names and values
        """
        return await self.evaluate("""
            (() => {
                const forms = document.querySelectorAll('form');
                const data = {};
                for (const form of forms) {
                    const inputs = form.querySelectorAll('input, textarea, select');
                    for (const input of inputs) {
                        if (input.name && input.value) {
                            data[input.name] = input.value;
                        }
                    }
                }
                return data;
            })()
        """)

    async def is_visible(self, selector: str) -> bool:
        """
        Check if an element is visible.

        Args:
            selector: CSS selector

        Returns:
            True if visible
        """
        result = await self.evaluate(f"""
            (() => {{
                const el = document.querySelector('{selector}');
                if (!el) return false;
                const style = window.getComputedStyle(el);
                return style.display !== 'none' && 
                       style.visibility !== 'hidden' && 
                       el.offsetParent !== null;
            }})()
        """)
        return result

    async def hover(self, selector: str) -> None:
        """
        Hover over an element.

        Args:
            selector: CSS selector
        """
        await self.evaluate(f"""
            (() => {{
                const el = document.querySelector('{selector}');
                if (el) el.dispatchEvent(new MouseEvent('mouseover', {{bubbles: true}}));
            }})()
        """)

    async def press_key(self, key: str) -> None:
        """
        Press a keyboard key.

        Args:
            key: Key to press (e.g., 'Enter', 'Escape', 'Tab')
        """
        await self.evaluate(f"""
            (() => {{
                document.dispatchEvent(new KeyboardEvent('keydown', {{key: '{key}', bubbles: true}}));
            }})()
        """)

    async def get_cookies(self) -> list[dict]:
        """
        Get all cookies from the current domain.

        Returns:
            List of cookie dictionaries
        """
        return await self.evaluate("""
            (() => {
                return document.cookie.split(';').map(c => {
                    const [name, value] = c.trim().split('=');
                    return {name, value};
                });
            })()
        """)

    async def get_local_storage(self) -> dict:
        """
        Get all localStorage data.

        Returns:
            Dictionary of localStorage items
        """
        return await self.evaluate("""
            (() => {
                const data = {};
                for (let i = 0; i < localStorage.length; i++) {
                    const key = localStorage.key(i);
                    data[key] = localStorage.getItem(key);
                }
                return data;
            })()
        """)

    def sync_goto(self, url: str) -> dict:
        """Synchronous version of goto."""
        return asyncio.run(self.goto(url))

    def sync_screenshot(self, path: Optional[str] = None) -> bytes:
        """Synchronous version of screenshot."""
        return asyncio.run(self.screenshot(path))

    def sync_close(self) -> None:
        """Synchronous version of close."""
        asyncio.run(self.close())

    def sync_analyze_page(self) -> str:
        """Synchronous version of analyze_page."""
        return asyncio.run(self.analyze_page())

    def sync_get_page_structure(self) -> dict:
        """Synchronous version of get_page_structure."""
        return asyncio.run(self.get_page_structure())

    def sync_click_text(self, text: str) -> bool:
        """Synchronous version of click_text."""
        return asyncio.run(self.click_text(text))

    def sync_click_by_description(self, description: str) -> bool:
        """Synchronous version of click_by_description."""
        return asyncio.run(self.click_by_description(description))

    def sync_type_by_label(self, label: str, text: str) -> bool:
        """Synchronous version of type_by_label."""
        return asyncio.run(self.type_by_label(label, text))

    def sync_wait_for_content(self, text: str, timeout: int = 30) -> bool:
        """Synchronous version of wait_for_content."""
        return asyncio.run(self.wait_for_content(text, timeout))

    def sync_get_title(self) -> str:
        """Synchronous version of get_title."""
        return asyncio.run(self.get_title())

    def sync_get_url(self) -> str:
        """Synchronous version of get_url."""
        return asyncio.run(self.get_url())

    def sync_get_all_text(self) -> str:
        """Synchronous version of get_all_text."""
        return asyncio.run(self.get_all_text())

    def sync_evaluate(self, script: str) -> Any:
        """Synchronous version of evaluate."""
        return asyncio.run(self.evaluate(script))


class LangChainBrowserTool:
    """LangChain tool for browser automation."""

    def __init__(self, api_key: str, base_url: str = "http://localhost:8050"):
        self.agent = BrowserAgent(api_key=api_key, base_url=base_url)

    async def goto(self, url: str) -> str:
        """Navigate to a URL and return the page title."""
        await self.agent.start()
        result = await self.agent.goto(url)
        title = await self.agent.get_title()
        return f"Navigated to {url}. Page title: {title}"

    async def get_content(self) -> str:
        """Get the visible text content of the page."""
        text = await self.agent.get_all_text()
        return text[:5000]  # Limit to 5000 chars

    async def screenshot(self, path: str = "screenshot.png") -> str:
        """Take a screenshot and save to file."""
        await self.agent.screenshot(path)
        return f"Screenshot saved to {path}"

    async def click(self, selector: str) -> str:
        """Click an element."""
        await self.agent.click(selector)
        return f"Clicked element: {selector}"

    async def type(self, selector: str, text: str) -> str:
        """Type text into an input."""
        await self.agent.type(selector, text)
        return f"Typed into {selector}"

    async def submit(self, selector: str) -> str:
        """Submit a form."""
        await self.agent.submit(selector)
        return f"Submitted form: {selector}"

    async def close(self) -> None:
        """Close the browser."""
        await self.agent.close()


def create_browser_tools(api_key: str, base_url: str = "http://localhost:8050"):
    """Create LangChain tools for browser automation."""
    from langchain.tools import Tool

    agent = BrowserAgent(api_key=api_key, base_url=base_url)

    tools = [
        Tool(
            name="browser_goto",
            description="Navigate to a URL. Input should be the URL string.",
            func=lambda url: asyncio.run(agent.start())
            or asyncio.run(agent.goto(url))
            or f"Navigated to {url}",
        ),
        Tool(
            name="browser_get_content",
            description="Get all visible text content from the current page.",
            func=lambda _: asyncio.run(agent.get_all_text()),
        ),
        Tool(
            name="browser_screenshot",
            description="Take a screenshot of the current page. Input is the file path.",
            func=lambda path: asyncio.run(agent.screenshot(path))
            or f"Screenshot saved to {path}",
        ),
        Tool(
            name="browser_click",
            description="Click an element by CSS selector.",
            func=lambda sel: asyncio.run(agent.click(sel)) or f"Clicked {sel}",
        ),
        Tool(
            name="browser_type",
            description="Type text into an input. Input format: 'selector|text'",
            func=lambda inp: asyncio.run(
                agent.type(inp.split("|")[0], inp.split("|")[1])
            )
            or "Typed text",
        ),
        Tool(
            name="browser_close",
            description="Close the browser and end the session.",
            func=lambda _: asyncio.run(agent.close()) or "Browser closed",
        ),
    ]

    return tools
