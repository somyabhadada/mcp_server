"""
MCP Interactive CLI Client
===========================

WHY THIS FILE EXISTS:
    This is the main entry point for the interactive client.
    It demonstrates the full MCP client workflow:

    1. CONNECT   — Spawn the server as a subprocess via stdio transport
    2. DISCOVER  — Call list_tools() to find available tools
    3. SELECT    — User picks a tool from the menu
    4. INPUT     — Prompt for required arguments
    5. CALL      — Send call_tool() request over JSON-RPC
    6. DISPLAY   — Pretty-print the response
    7. REPEAT    — Loop until user exits

HOW MCP CLIENT COMMUNICATION WORKS:
    ┌─────────┐    stdio pipes     ┌─────────┐
    │  Client  │ ◄──────────────► │  Server  │
    │ (this)   │   JSON-RPC 2.0   │ (server/ │
    │          │   over stdin/out  │  server  │
    └─────────┘                    │  .py)    │
                                   └─────────┘

    The client uses:
    - StdioServerParameters: tells the SDK how to launch the server
    - stdio_client: creates the subprocess and provides read/write streams
    - ClientSession: high-level API for initialize, list_tools, call_tool

HOW TOOL DISCOVERY WORKS:
    session.list_tools() returns a ListToolsResult containing Tool objects.
    Each Tool has:
    - name: the tool's identifier
    - description: human-readable description
    - inputSchema: JSON Schema describing required arguments

    This is one of MCP's key advantages over REST:
    the client doesn't need hardcoded endpoint knowledge.
    It discovers capabilities dynamically.

Usage:
    uv run python client/client.py
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import sys
import time
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from client.ui import (
    console,
    get_menu_choice,
    get_tool_inputs,
    print_banner,
    print_error,
    print_result,
    print_status,
    print_tool_info,
    print_tools,
)

# ─────────────────────────────────────────────
# Logging Setup
# ─────────────────────────────────────────────

os.makedirs("logs", exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.FileHandler("logs/app.log", encoding="utf-8"),
    ],
)

logger = logging.getLogger("mcp.client")


# ─────────────────────────────────────────────
# Server Connection Parameters
# ─────────────────────────────────────────────

# StdioServerParameters tells the MCP SDK how to launch the server.
# The SDK will spawn this as a subprocess and pipe JSON-RPC
# messages through stdin/stdout.
SERVER_PARAMS = StdioServerParameters(
    command="uv",
    args=["run", "python", "-m", "server.server"],
    env=None,  # inherit current environment
)


# ─────────────────────────────────────────────
# Tool metadata storage
# ─────────────────────────────────────────────

def _tools_to_list(tools_result: Any) -> list[dict[str, Any]]:
    """Convert ListToolsResult to a list of dicts for our UI.

    Args:
        tools_result: The result from session.list_tools().

    Returns:
        List of tool metadata dicts.
    """
    tool_list: list[dict[str, Any]] = []
    for tool in tools_result.tools:
        tool_list.append({
            "name": tool.name,
            "description": tool.description or "No description",
            "inputSchema": tool.inputSchema if hasattr(tool, "inputSchema") else {},
        })
    return tool_list


# ─────────────────────────────────────────────
# Main Client Loop
# ─────────────────────────────────────────────

async def run_client() -> None:
    """Run the interactive MCP client.

    This function:
    1. Connects to the MCP server via stdio
    2. Discovers available tools
    3. Runs an interactive menu loop
    """
    logger.info("Client starting — connecting to MCP server...")

    try:
        # STEP 1: Connect to the server
        # stdio_client spawns the server subprocess and provides
        # read/write streams for JSON-RPC communication.
        async with stdio_client(SERVER_PARAMS) as (read_stream, write_stream):
            logger.info("stdio transport established")

            # STEP 2: Create a session and initialize
            # ClientSession handles the MCP protocol lifecycle:
            # - Sends the initialize request
            # - Negotiates capabilities
            # - Provides list_tools() and call_tool() methods
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                logger.info("MCP session initialized")

                # STEP 3: Discover tools
                # list_tools() asks the server for all registered tools.
                # The server responds with names, descriptions, and
                # JSON Schemas for each tool's inputs.
                tools_result = await session.list_tools()
                tools = _tools_to_list(tools_result)
                logger.info("Discovered %d tools: %s",
                            len(tools),
                            [t["name"] for t in tools])

                # Display the startup UI
                print_banner()
                print_tools(tools)

                # STEP 4: Interactive loop
                while True:
                    try:
                        choice = get_menu_choice()

                        # ─── Exit ───
                        if choice in ("exit", "quit", "q"):
                            console.print("\n[bold green]Goodbye![/bold green]\n")
                            logger.info("Client exiting normally")
                            break

                        # ─── Tool Info (Stretch Goal) ───
                        if choice.startswith("info "):
                            tool_name = choice.split(" ", 1)[1].strip()
                            matching = [t for t in tools if t["name"] == tool_name]
                            if matching:
                                print_tool_info(matching[0])
                            else:
                                print_error(
                                    f"Unknown tool: '{tool_name}'. "
                                    f"Available: {', '.join(t['name'] for t in tools)}"
                                )
                            continue

                        # ─── Chat Mode ───
                        if choice == "chat":
                            console.print(
                                "\n[bold magenta]>> Entering chat mode. "
                                "Type 'menu' to return.[/bold magenta]\n"
                            )
                            await _chat_loop(session, tools)
                            print_tools(tools)
                            continue

                        # ─── Tool Selection by Number ───
                        try:
                            tool_idx = int(choice) - 1
                            if 0 <= tool_idx < len(tools):
                                selected_tool = tools[tool_idx]["name"]
                            else:
                                print_error(
                                    f"Invalid number. Choose 1-{len(tools)}."
                                )
                                continue
                        except ValueError:
                            # Try matching by name directly
                            matching = [t for t in tools if t["name"] == choice]
                            if matching:
                                selected_tool = matching[0]["name"]
                            else:
                                print_error(
                                    f"Unknown command: '{choice}'. "
                                    "Enter a tool number, 'info <name>', "
                                    "'chat', or 'exit'."
                                )
                                continue

                        # ─── Get Inputs ───
                        inputs = get_tool_inputs(selected_tool)

                        # ─── Call Tool ───
                        print_status(f"Calling {selected_tool}...")
                        start_time = time.time()
                        logger.info("Calling tool: %s with args: %s",
                                    selected_tool, inputs)

                        # STEP 5: call_tool()
                        # This sends a JSON-RPC request to the server:
                        #   {"method": "tools/call",
                        #    "params": {"name": "...", "arguments": {...}}}
                        # The server routes it to the matching @mcp.tool()
                        # function and returns the result.
                        result = await session.call_tool(
                            selected_tool,
                            arguments=inputs,
                        )

                        elapsed = time.time() - start_time
                        logger.info("Tool %s completed in %.3fs",
                                    selected_tool, elapsed)

                        # STEP 6: Display result
                        # The result contains content items. For our tools
                        # that return JSON strings, we parse the text.
                        if result.content:
                            for content_item in result.content:
                                if hasattr(content_item, "text"):
                                    print_result(content_item.text)
                                else:
                                    print_result(str(content_item))
                        else:
                            print_error("No response content received.")

                        console.print(
                            f"[dim]Completed in {elapsed:.3f}s[/dim]\n"
                        )

                    except KeyboardInterrupt:
                        console.print(
                            "\n[bold green]Interrupted. Goodbye![/bold green]\n"
                        )
                        logger.info("Client interrupted by user")
                        break
                    except EOFError:
                        console.print(
                            "\n[bold green]Goodbye![/bold green]\n"
                        )
                        logger.info("Client EOF — stdin closed")
                        break
                    except Exception as exc:
                        print_error(f"Unexpected error: {exc}")
                        logger.exception("Unexpected error in client loop")

    except ConnectionError as exc:
        print_error(f"Could not connect to MCP server: {exc}")
        logger.error("Connection failed: %s", exc)
    except FileNotFoundError:
        print_error(
            "Server script not found. Make sure you're running from "
            "the project root directory."
        )
        logger.error("Server script not found")
    except Exception as exc:
        print_error(f"Failed to start client: {exc}")
        logger.exception("Client startup failed")


# ─────────────────────────────────────────────
# Inline Chat Mode
# ─────────────────────────────────────────────

async def _chat_loop(
    session: ClientSession,
    tools: list[dict[str, Any]],
) -> None:
    """Run a simple keyword-matching chat loop.

    This is a lightweight version of the chat interface.
    For the full standalone version, see chat.py.

    Args:
        session: Active MCP client session.
        tools: List of available tool metadata.
    """
    from client.chat import parse_intent

    while True:
        try:
            user_input = console.input("[bold cyan]You:[/bold cyan] ").strip()

            if user_input.lower() in ("menu", "back", "exit"):
                console.print(
                    "\n[bold magenta]Returning to tool menu...[/bold magenta]\n"
                )
                break

            if not user_input:
                continue

            # Parse the user's natural language input
            intent = parse_intent(user_input)

            if intent is None:
                from client.ui import print_chat_response
                print_chat_response(
                    "I'm not sure what tool to use for that. "
                    "Try asking about weather, calculations, time, quotes, or UUIDs."
                )
                continue

            tool_name, arguments = intent
            print_status(f"Calling {tool_name} tool...")
            logger.info("Chat -> tool: %s, args: %s", tool_name, arguments)

            result = await session.call_tool(tool_name, arguments=arguments)

            if result.content:
                for content_item in result.content:
                    if hasattr(content_item, "text"):
                        # Parse the response for a friendly chat message
                        try:
                            data = json.loads(content_item.text)
                            _format_chat_result(tool_name, data)
                        except json.JSONDecodeError:
                            from client.ui import print_chat_response
                            print_chat_response(content_item.text)

        except KeyboardInterrupt:
            console.print(
                "\n[bold magenta]Returning to tool menu...[/bold magenta]\n"
            )
            break


def _format_chat_result(tool_name: str, data: dict[str, Any]) -> None:
    """Format a tool result as a friendly chat message.

    Args:
        tool_name: Name of the tool that produced the result.
        data: Parsed response dict.
    """
    from client.ui import print_chat_response

    if not data.get("success", False):
        print_chat_response(f"[ERROR] {data.get('error', 'Unknown error')}")
        return

    result_data = data.get("data", {})

    if tool_name == "current_time":
        print_chat_response(f"[TIME] The current UTC time is: {result_data.get('current_time', 'N/A')}")
    elif tool_name == "calculator":
        print_chat_response(f"[CALC] Result: {result_data.get('result', 'N/A')}")
    elif tool_name == "random_quote":
        print_chat_response(f"[QUOTE] {result_data.get('quote', 'N/A')}")
    elif tool_name == "weather":
        city = result_data.get("city", "")
        temp = result_data.get("temperature", "")
        cond = result_data.get("condition", "")
        print_chat_response(f"[WEATHER] {city}: {temp}, {cond}")
    elif tool_name == "uuid_generator":
        print_chat_response(f"[UUID] Generated UUID: {result_data.get('uuid', 'N/A')}")
    else:
        print_chat_response(json.dumps(result_data, indent=2))


# ─────────────────────────────────────────────
# Entry Point
# ─────────────────────────────────────────────

def main() -> None:
    """Entry point for the interactive client."""
    try:
        asyncio.run(run_client())
    except KeyboardInterrupt:
        console.print("\n[bold green]👋 Goodbye![/bold green]\n")


if __name__ == "__main__":
    main()
