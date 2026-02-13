"""Example: Using BrowserAgent with LangChain."""

import asyncio
from browserstation import BrowserAgent, create_browser_tools
from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate


# Example 1: Direct agent usage
async def direct_usage():
    agent = BrowserAgent(
        api_key="your-api-key",
        base_url="http://localhost:8050",
    )

    # Start and navigate
    await agent.start()
    await agent.goto("https://www.google.com")

    # Search (type into search box and submit)
    await agent.type('textarea[name="q"]', "BrowserStation GitHub")
    await agent.submit('form[action="/search"]')

    # Wait for results
    await agent.wait_for_selector("#search")

    # Get results
    results = await agent.evaluate("""
        Array.from(document.querySelectorAll('#search h3')).map(h => h.innerText).slice(0, 5)
    """)
    print("Search results:", results)

    # Screenshot
    await agent.screenshot("search_results.png")

    await agent.close()


# Example 2: Using LangChain tools
def langchain_example():
    # Create the browser tools
    tools = create_browser_tools(
        api_key="your-api-key",
        base_url="http://localhost:8050",
    )

    # Create LangChain components
    llm = ChatOpenAI(model="gpt-4")
    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", "You are a helpful assistant that can browse the web."),
            ("human", "{input}"),
        ]
    )

    # Create agent
    agent = create_tool_calling_agent(llm, tools, prompt)
    executor = AgentExecutor(agent=agent, tools=tools, verbose=True)

    # Use the agent
    result = executor.invoke({"input": "Go to example.com and tell me what you see"})

    print(result["output"])


# Example 3: Simple CLI tool
def cli_example():
    """Simple CLI for browsing."""
    import sys

    if len(sys.argv) < 2:
        print("Usage: python -m browserstation <url>")
        sys.exit(1)

    url = sys.argv[1]
    agent = BrowserAgent(api_key="your-api-key")

    asyncio.run(agent.start())
    asyncio.run(agent.goto(url))

    print(f"Title: {asyncio.run(agent.get_title())}")
    print(f"URL: {asyncio.run(agent.get_url())}")
    print(f"\nPage content:\n{asyncio.run(agent.get_all_text())[:2000]}")

    asyncio.run(agent.screenshot("page.png"))
    print("\nScreenshot saved to page.png")

    asyncio.run(agent.close())


if __name__ == "__main__":
    asyncio.run(direct_usage())
