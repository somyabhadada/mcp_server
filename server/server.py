"""
MCP Server — Tool Registration & Entry Point
=============================================

WHY THIS FILE EXISTS:
    This is the heart of the MCP server.  It creates a FastMCP instance,
    registers tools using the @mcp.tool() decorator, and starts the
    stdio transport listener.

HOW MCP TOOL REGISTRATION WORKS:
    1. We create a FastMCP instance:  mcp = FastMCP("Server Name")
    2. We decorate functions with @mcp.tool()
    3. FastMCP auto-generates a JSON Schema from the function signature
    4. When a client calls list_tools(), FastMCP returns these schemas
    5. When a client calls call_tool(name, args), FastMCP routes to
       the matching function, deserializes arguments, calls it,
       and serializes the return value.

HOW TRANSPORT WORKS:
    FastMCP uses stdio transport by default:
    - The server reads JSON-RPC requests from STDIN
    - The server writes JSON-RPC responses to STDOUT
    - This means we must NEVER print() to stdout — it would corrupt
      the protocol.  Diagnostics go to stderr or to a log file.

    The client spawns this script as a subprocess and communicates
    through the subprocess's stdin/stdout pipes.

ADDING A NEW TOOL:
    1. Write the business logic in tools.py
    2. Add a Pydantic model in models.py (if inputs need validation)
    3. Add a @mcp.tool() decorated function here that calls your logic
    That's it! The client will auto-discover the new tool.

Usage:
    uv run python server/server.py
"""

from __future__ import annotations

import json
import logging
import os
import sys
from typing import Any

from mcp.server.fastmcp import FastMCP

from server.tools import (
    calculate,
    generate_uuid,
    get_current_time,
    get_random_quote,
    get_weather,
)

# ─────────────────────────────────────────────
# Logging Configuration
# ─────────────────────────────────────────────
# IMPORTANT: In stdio mode, stdout is reserved for JSON-RPC.
# We log to a file and optionally to stderr (never stdout).
# ─────────────────────────────────────────────

# Ensure the logs directory exists
os.makedirs("logs", exist_ok=True)

# Configure the root logger
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        # File handler — persistent log
        logging.FileHandler("logs/app.log", encoding="utf-8"),
        # Stderr handler — live debugging (safe in stdio mode)
        logging.StreamHandler(sys.stderr),
    ],
)

logger = logging.getLogger("mcp.server")


# ─────────────────────────────────────────────
# Create the FastMCP Server
# ─────────────────────────────────────────────
# FastMCP is the high-level API from the official MCP Python SDK.
# It handles all protocol details: JSON-RPC framing, schema
# generation, request routing, and error handling.
# ─────────────────────────────────────────────

mcp = FastMCP(
    "MCP Learning Server",
    # Server description shown during initialization
)

logger.info("FastMCP server instance created: 'MCP Learning Server'")


# ─────────────────────────────────────────────
# Tool 1 — Current Time
# ─────────────────────────────────────────────

@mcp.tool(
    name="current_time",
    description="Get the current UTC time in ISO 8601 format. No input required.",
)
def tool_current_time() -> str:
    """Get the current UTC time.

    Returns:
        JSON string with the current time.
    """
    logger.info("Tool called: current_time")
    result: dict[str, Any] = get_current_time()
    logger.info("Tool result: current_time → %s", result)
    return json.dumps(result)


# ─────────────────────────────────────────────
# Tool 2 — Calculator
# ─────────────────────────────────────────────

@mcp.tool(
    name="calculator",
    description=(
        "Perform arithmetic operations on two numbers. "
        "Supported operations: add, subtract, multiply, divide."
    ),
)
def tool_calculator(a: float, b: float, operation: str) -> str:
    """Add, subtract, multiply, or divide two numbers.

    Args:
        a: First number.
        b: Second number.
        operation: One of 'add', 'subtract', 'multiply', 'divide'.

    Returns:
        JSON string with the calculation result.
    """
    logger.info("Tool called: calculator(a=%s, b=%s, op=%s)", a, b, operation)
    result: dict[str, Any] = calculate(a, b, operation)
    logger.info("Tool result: calculator → %s", result)
    return json.dumps(result)


# ─────────────────────────────────────────────
# Tool 3 — Random Quote
# ─────────────────────────────────────────────

@mcp.tool(
    name="random_quote",
    description="Get a random inspirational quote. No input required.",
)
def tool_random_quote() -> str:
    """Return a random inspirational quote.

    Returns:
        JSON string with a quote.
    """
    logger.info("Tool called: random_quote")
    result: dict[str, Any] = get_random_quote()
    logger.info("Tool result: random_quote → %s", result)
    return json.dumps(result)


# ─────────────────────────────────────────────
# Tool 4 — Mock Weather
# ─────────────────────────────────────────────

@mcp.tool(
    name="weather",
    description=(
        "Get mock weather data for an Indian city. "
        "Supported cities: Jaipur, Delhi, Mumbai, Bangalore, "
        "Chennai, Kolkata, Hyderabad, Pune."
    ),
)
def tool_weather(city: str) -> str:
    """Get weather data for a city.

    Args:
        city: Name of the city (case-insensitive).

    Returns:
        JSON string with temperature and condition.
    """
    logger.info("Tool called: weather(city=%s)", city)
    result: dict[str, Any] = get_weather(city)
    logger.info("Tool result: weather → %s", result)
    return json.dumps(result)


# ─────────────────────────────────────────────
# Tool 5 (Bonus) — UUID Generator
# ─────────────────────────────────────────────

@mcp.tool(
    name="uuid_generator",
    description="Generate a random UUID (version 4). No input required.",
)
def tool_uuid_generator() -> str:
    """Generate a random UUID.

    Returns:
        JSON string with a UUID.
    """
    logger.info("Tool called: uuid_generator")
    result: dict[str, Any] = generate_uuid()
    logger.info("Tool result: uuid_generator → %s", result)
    return json.dumps(result)


# ─────────────────────────────────────────────
# Entry Point
# ─────────────────────────────────────────────
# When run directly, start the MCP server using stdio transport.
# The server will listen for JSON-RPC messages on stdin and
# respond on stdout.
# ─────────────────────────────────────────────

if __name__ == "__main__":
    logger.info("Starting MCP Learning Server (stdio transport)...")
    logger.info("Registered tools: current_time, calculator, random_quote, weather, uuid_generator")
    mcp.run()
