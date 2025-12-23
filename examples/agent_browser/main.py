# -*- coding: utf-8 -*-
"""The main entry point of the browser agent example."""
import asyncio
import os
import shutil
from pathlib import Path

from agentscope.formatter import DashScopeChatFormatter
from agentscope.memory import InMemoryMemory
from agentscope.model import DashScopeChatModel
from agentscope.tool import Toolkit
from agentscope.mcp import StdIOStatefulClient
from agentscope.agent import UserAgent

from browser_agent import BrowserAgent  # pylint: disable=C0411


def find_npx() -> str:
    """Find npx executable in common locations."""
    # First try which/shutil.which
    npx_path = shutil.which("npx")
    if npx_path:
        return npx_path
    
    # Common Node.js installation paths
    common_paths = [
        "/usr/local/nodejs/bin/npx",
        "/usr/bin/npx",
        "/opt/nodejs/bin/npx",
        str(Path.home() / ".nvm/versions/node" / "*" / "bin/npx"),
    ]
    
    for path in common_paths:
        if "*" in path:
            # Handle glob patterns
            import glob
            matches = glob.glob(path)
            if matches:
                return matches[0]
        elif os.path.exists(path) and os.access(path, os.X_OK):
            return path
    
    return "npx"  # Fallback to just "npx" and let the system handle it


async def main() -> None:
    """The main entry point for the browser agent example."""
    # Find npx executable
    npx_cmd = find_npx()
    
    # Setup toolkit with browser tools from MCP server
    toolkit = Toolkit()
    browser_client = StdIOStatefulClient(
        name="playwright-mcp",
        command=npx_cmd,
        args=["@playwright/mcp@latest"],
    )

    try:
        # Connect to the browser client
        await browser_client.connect()
        await toolkit.register_mcp_client(browser_client)

        # Create browser agent
        agent = BrowserAgent(
            name="BrowserBot",
            model=DashScopeChatModel(
                api_key=os.environ.get("DASHSCOPE_API_KEY"),
                model_name="qwen-max",
                stream=True,
            ),
            formatter=DashScopeChatFormatter(),
            memory=InMemoryMemory(),
            toolkit=toolkit,
            max_iters=50,
            start_url="https://www.google.com",
        )
        user = UserAgent("Bob")

        msg = None
        while True:
            msg = await user(msg)
            if msg.get_text_content() == "exit":
                break
            msg = await agent(msg)

    except FileNotFoundError as e:
        print(f"❌ Error: Command not found - {e}")
        print("\n💡 Troubleshooting:")
        print("   1. Make sure Node.js and npm are installed")
        print("   2. Verify npx is available: npx --version")
        print("   3. If npx is not in PATH, install it or add it to PATH")
        print("   4. On some systems, you may need: sudo apt install npm")
        print("\n📝 The browser agent requires npx to run the Playwright MCP server.")
        print("   Install it with: npm install -g @playwright/mcp")
        print("   Or ensure npx is in your PATH.")
    except Exception as e:
        print(f"❌ An error occurred: {e}")
        print("Cleaning up browser client...")
    finally:
        # Ensure browser client is always closed,
        # regardless of success or failure
        try:
            await browser_client.close()
            print("Browser client closed successfully.")
        except Exception as cleanup_error:
            print(f"Error while closing browser client: {cleanup_error}")


if __name__ == "__main__":
    print("Starting Browser Agent Example...")
    print(
        "The browser agent will use "
        "playwright-mcp (https://github.com/microsoft/playwright-mcp)."
    )
    
    # Check if npx is available before starting
    npx_cmd = find_npx()
    if npx_cmd == "npx" and not shutil.which("npx"):
        print("\n⚠️  Warning: npx not found in PATH.")
        print("   The browser agent requires npx to run the Playwright MCP server.")
        print("   Please ensure Node.js and npm are installed, and npx is in your PATH.")
        print("   You can test with: npx --version")
        print()
    
    print("Make sure the MCP server can be installed by `npx @playwright/mcp@latest`")
    print()

    asyncio.run(main())
