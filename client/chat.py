"""
AI Chat Interface — Natural Language Tool Invocation
====================================================

WHY THIS FILE EXISTS:
    This module demonstrates how an AI assistant might use MCP tools.
    Instead of selecting tools by number, the user types natural
    language like "What's the weather in Delhi?" and the system
    maps that to the correct MCP tool call.

HOW IT WORKS:
    1. User types a message in plain English
    2. parse_intent() uses keyword matching and regex to determine:
       - Which tool to call
       - What arguments to extract
    3. The tool is called via the MCP session
    4. The result is formatted as a friendly chat response

EDUCATIONAL NOTE:
    In production, an LLM would handle intent parsing.  The keyword
    approach here shows the *concept* without requiring API keys.
    The architecture is modular: swap parse_intent() with an LLM
    call and everything else stays the same.

Usage (standalone):
    uv run python client/chat.py

Usage (from client.py):
    Type 'chat' in the interactive menu
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from client.ui import (
    console,
    print_banner,
    print_chat_response,
    print_error,
    print_status,
)

logger = logging.getLogger("mcp.chat")


# ─────────────────────────────────────────────
# Intent Parsing (Keyword Matching)
# ─────────────────────────────────────────────

def parse_intent(user_input: str) -> tuple[str, dict[str, Any]] | None:
    """Parse natural language into a tool name and arguments.

    Uses keyword matching and regex patterns to determine user intent.
    Returns None if no tool matches.

    Args:
        user_input: The user's message in natural language.

    Returns:
        Tuple of (tool_name, arguments) or None.

    Examples:
        >>> parse_intent("What's the weather in Jaipur?")
        ("weather", {"city": "Jaipur"})

        >>> parse_intent("Multiply 45 and 87")
        ("calculator", {"a": 45.0, "b": 87.0, "operation": "multiply"})
    """
    text = user_input.lower().strip()

    # ─── Weather ───
    # Match patterns like:
    #   "weather in Delhi"
    #   "what's the weather in Jaipur?"
    #   "temperature in Mumbai"
    #   "how's the weather in Chennai"
    weather_patterns = [
        r"weather\s+(?:in|for|at)\s+(\w+)",
        r"temperature\s+(?:in|for|at)\s+(\w+)",
        r"how(?:'s|s| is)\s+(?:the\s+)?weather\s+(?:in|at|for)\s+(\w+)",
        r"(?:what(?:'s|s| is)\s+(?:the\s+)?)?weather\s+(?:in|for)\s+(\w+)",
    ]
    for pattern in weather_patterns:
        match = re.search(pattern, text)
        if match:
            city = match.group(1).strip().title()
            return ("weather", {"city": city})

    # If text contains weather-related words but no city pattern
    if any(word in text for word in ["weather", "temperature", "forecast"]):
        # Try to find any capitalized word as city
        words = user_input.split()
        for word in words:
            cleaned = word.strip("?!.,")
            if cleaned and cleaned[0].isupper() and cleaned.lower() not in {
                "what", "what's", "how", "how's", "the", "is", "in", "for",
                "tell", "me", "get", "show", "check", "i",
            }:
                return ("weather", {"city": cleaned})

    # ─── Calculator ───
    # Match patterns like:
    #   "add 10 and 20"
    #   "multiply 45 by 87"
    #   "what is 100 divided by 5"
    #   "subtract 30 from 50"
    #   "10 + 20"
    #   "calculate 15 * 3"

    # Operation words to MCP operation names
    op_map: dict[str, str] = {
        "add": "add", "plus": "add", "sum": "add", "+": "add",
        "subtract": "subtract", "minus": "subtract", "-": "subtract",
        "multiply": "multiply", "times": "multiply", "x": "multiply", "*": "multiply",
        "divide": "divide", "divided": "divide", "/": "divide",
    }

    # Pattern: "operation number and/by number"
    calc_pattern = r"(add|subtract|multiply|divide|plus|minus|times)\s+(-?\d+\.?\d*)\s+(?:and|by|with|to|from)?\s*(-?\d+\.?\d*)"
    match = re.search(calc_pattern, text)
    if match:
        op = op_map.get(match.group(1), match.group(1))
        return ("calculator", {
            "a": float(match.group(2)),
            "b": float(match.group(3)),
            "operation": op,
        })

    # Pattern: "number operation number"  (e.g., "45 * 87" or "10 plus 20")
    calc_pattern2 = r"(-?\d+\.?\d*)\s*([\+\-\*\/x]|plus|minus|times|divided\s*by)\s*(-?\d+\.?\d*)"
    match = re.search(calc_pattern2, text)
    if match:
        op_str = match.group(2).strip()
        op = op_map.get(op_str, op_str)
        if "divided" in op_str:
            op = "divide"
        return ("calculator", {
            "a": float(match.group(1)),
            "b": float(match.group(3)),
            "operation": op,
        })

    # Pattern: "what is number op number"
    calc_pattern3 = r"what\s+is\s+(-?\d+\.?\d*)\s*([\+\-\*\/x]|plus|minus|times|divided\s*by)\s*(-?\d+\.?\d*)"
    match = re.search(calc_pattern3, text)
    if match:
        op_str = match.group(2).strip()
        op = op_map.get(op_str, op_str)
        if "divided" in op_str:
            op = "divide"
        return ("calculator", {
            "a": float(match.group(1)),
            "b": float(match.group(3)),
            "operation": op,
        })

    # ─── Time ───
    if any(word in text for word in ["time", "clock", "what time", "current time"]):
        return ("current_time", {})

    # ─── Quote ───
    if any(word in text for word in ["quote", "inspiration", "inspire", "motivate", "motivation"]):
        return ("random_quote", {})

    # ─── UUID ───
    if any(word in text for word in ["uuid", "unique id", "generate id", "id"]):
        return ("uuid_generator", {})

    return None


# ─────────────────────────────────────────────
# Standalone Chat Client
# ─────────────────────────────────────────────

async def run_chat() -> None:
    """Run the standalone chat interface.

    Connects to the MCP server and enters a conversational loop.
    """
    os.makedirs("logs", exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            logging.FileHandler("logs/app.log", encoding="utf-8"),
        ],
    )

    server_params = StdioServerParameters(
        command="uv",
        args=["run", "python", "-m", "server.server"],
        env=None,
    )

    console.print()
    console.print("[bold cyan]>> MCP Chat Interface[/bold cyan]")
    console.print("[dim]Ask me about weather, calculations, time, quotes, or UUIDs.[/dim]")
    console.print("[dim]Type 'exit' to quit.[/dim]\n")

    try:
        async with stdio_client(server_params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                logger.info("Chat client connected to MCP server")

                while True:
                    try:
                        user_input = console.input("[bold cyan]You:[/bold cyan] ").strip()

                        if user_input.lower() in ("exit", "quit", "q", "bye"):
                            console.print("\n[bold green]Goodbye![/bold green]\n")
                            break

                        if not user_input:
                            continue

                        intent = parse_intent(user_input)

                        if intent is None:
                            print_chat_response(
                                "I'm not sure how to help with that. "
                                "Try asking about:\n"
                                "  - Weather in a city (e.g., 'weather in Jaipur')\n"
                                "  - Math (e.g., 'multiply 45 and 87')\n"
                                "  - Current time\n"
                                "  - An inspirational quote\n"
                                "  - Generate a UUID"
                            )
                            continue

                        tool_name, arguments = intent
                        print_status(f"Calling {tool_name} tool...")
                        logger.info("Chat -> %s(%s)", tool_name, arguments)

                        result = await session.call_tool(
                            tool_name, arguments=arguments
                        )

                        if result.content:
                            for item in result.content:
                                if hasattr(item, "text"):
                                    try:
                                        data = json.loads(item.text)
                                        _format_response(tool_name, data)
                                    except json.JSONDecodeError:
                                        print_chat_response(item.text)

                    except KeyboardInterrupt:
                        console.print("\n[bold green]Goodbye![/bold green]\n")
                        break

    except Exception as exc:
        print_error(f"Failed to connect to MCP server: {exc}")
        logger.exception("Chat client failed")


def _format_response(tool_name: str, data: dict[str, Any]) -> None:
    """Format tool response as a friendly chat message.

    Args:
        tool_name: Name of the tool.
        data: Parsed response dict.
    """
    if not data.get("success", False):
        print_chat_response(f"[ERROR] {data.get('error', 'Something went wrong')}")
        return

    result = data.get("data", {})

    if tool_name == "current_time":
        print_chat_response(
            f"[TIME] The current UTC time is: {result.get('current_time', 'N/A')}"
        )
    elif tool_name == "calculator":
        print_chat_response(f"[CALC] The answer is: {result.get('result', 'N/A')}")
    elif tool_name == "random_quote":
        print_chat_response(f"[QUOTE] \"{result.get('quote', 'N/A')}\"")
    elif tool_name == "weather":
        city = result.get("city", "")
        temp = result.get("temperature", "")
        cond = result.get("condition", "")
        print_chat_response(f"[WEATHER] Weather in {city}: {temp}, {cond}")
    elif tool_name == "uuid_generator":
        print_chat_response(f"[UUID] Here's your UUID: {result.get('uuid', 'N/A')}")
    else:
        print_chat_response(json.dumps(result, indent=2))


# ─────────────────────────────────────────────
# Entry Point
# ─────────────────────────────────────────────

def main() -> None:
    """Entry point for the standalone chat client."""
    try:
        asyncio.run(run_chat())
    except KeyboardInterrupt:
        console.print("\n[bold green]Goodbye![/bold green]\n")


if __name__ == "__main__":
    main()
