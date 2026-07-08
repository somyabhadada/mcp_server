"""
Tool Business Logic
====================

WHY THIS FILE EXISTS:
    This file contains the *pure business logic* for every MCP tool.
    None of these functions know anything about MCP, JSON-RPC, or
    network transport.  They accept plain Python arguments and return
    plain Python dicts.

    Benefits:
    - Testable without starting an MCP server.
    - Reusable in other contexts (CLI scripts, REST APIs, etc.).
    - Easy to understand — each function does exactly one thing.

HOW IT CONNECTS TO MCP:
    server.py imports these functions and wraps them with
    @mcp.tool() decorators.  The MCP framework handles
    serialization/deserialization automatically.

RESPONSE FORMAT:
    Every function returns a consistent dict through ToolResponse:
        {"success": true,  "data": { ... }}
        {"success": false, "error": "..."}
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from random import choice
from typing import Any

from pydantic import ValidationError

from server.models import CalculatorInput, Operation, ToolResponse, WeatherInput
from server.quotes import QUOTES


# ─────────────────────────────────────────────
# Tool 1 — Current Time
# ─────────────────────────────────────────────

def get_current_time() -> dict[str, Any]:
    """Return the current UTC time in ISO 8601 format.

    Returns:
        Consistent response with current_time field.

    Example:
        >>> get_current_time()
        {"success": True, "data": {"current_time": "2026-07-01T12:00:00Z"}}
    """
    now = datetime.now(timezone.utc)
    return ToolResponse.ok(current_time=now.strftime("%Y-%m-%dT%H:%M:%SZ"))


# ─────────────────────────────────────────────
# Tool 2 — Calculator
# ─────────────────────────────────────────────

def calculate(a: float, b: float, operation: str) -> dict[str, Any]:
    """Perform an arithmetic operation on two numbers.

    Args:
        a: First operand.
        b: Second operand.
        operation: One of 'add', 'subtract', 'multiply', 'divide'.

    Returns:
        Consistent response with result field, or an error.

    Example:
        >>> calculate(10, 20, "add")
        {"success": True, "data": {"result": 30.0}}
    """
    # Validate input through Pydantic
    try:
        validated = CalculatorInput(a=a, b=b, operation=operation)
    except ValidationError as exc:
        # Extract a friendly error message from Pydantic
        errors = exc.errors()
        messages = [f"{e['loc'][-1]}: {e['msg']}" for e in errors]
        return ToolResponse.fail("; ".join(messages))

    # Perform the calculation
    op = validated.operation
    if op == Operation.ADD:
        result = validated.a + validated.b
    elif op == Operation.SUBTRACT:
        result = validated.a - validated.b
    elif op == Operation.MULTIPLY:
        result = validated.a * validated.b
    elif op == Operation.DIVIDE:
        if validated.b == 0:
            return ToolResponse.fail("Division by zero is not allowed")
        result = validated.a / validated.b
    else:
        return ToolResponse.fail(f"Unknown operation: {operation}")

    return ToolResponse.ok(result=result)


# ─────────────────────────────────────────────
# Tool 3 — Random Quote
# ─────────────────────────────────────────────

def get_random_quote() -> dict[str, Any]:
    """Return a random inspirational quote.

    Picks from an internal list of 25 quotes — no external API needed.

    Returns:
        Consistent response with quote field.

    Example:
        >>> get_random_quote()
        {"success": True, "data": {"quote": "Stay hungry, stay foolish. — Steve Jobs"}}
    """
    return ToolResponse.ok(quote=choice(QUOTES))


# ─────────────────────────────────────────────
# Tool 4 — Mock Weather
# ─────────────────────────────────────────────

# Mock weather data for Indian cities
_WEATHER_DATA: dict[str, dict[str, str]] = {
    "Jaipur":    {"temperature": "35°C", "condition": "Sunny"},
    "Delhi":     {"temperature": "38°C", "condition": "Hazy"},
    "Mumbai":    {"temperature": "30°C", "condition": "Humid"},
    "Bangalore": {"temperature": "25°C", "condition": "Cloudy"},
    "Chennai":   {"temperature": "33°C", "condition": "Partly Cloudy"},
    "Kolkata":   {"temperature": "32°C", "condition": "Rainy"},
    "Hyderabad": {"temperature": "34°C", "condition": "Sunny"},
    "Pune":      {"temperature": "28°C", "condition": "Pleasant"},
}


def get_weather(city: str) -> dict[str, Any]:
    """Get mock weather data for an Indian city.

    Args:
        city: Name of the city (case-insensitive).

    Returns:
        Consistent response with city, temperature, and condition.
        Returns an error if the city is not found.

    Example:
        >>> get_weather("Jaipur")
        {"success": True, "data": {"city": "Jaipur", "temperature": "35°C", "condition": "Sunny"}}
    """
    # Validate input through Pydantic
    try:
        validated = WeatherInput(city=city)
    except ValidationError as exc:
        errors = exc.errors()
        messages = [f"{e['loc'][-1]}: {e['msg']}" for e in errors]
        return ToolResponse.fail("; ".join(messages))

    # Look up the city in mock data
    weather = _WEATHER_DATA.get(validated.city)
    if weather is None:
        available = ", ".join(sorted(_WEATHER_DATA.keys()))
        return ToolResponse.fail(
            f"City '{validated.city}' not found. "
            f"Available cities: {available}"
        )

    return ToolResponse.ok(
        city=validated.city,
        temperature=weather["temperature"],
        condition=weather["condition"],
    )


# ─────────────────────────────────────────────
# Tool 5 (Bonus) — UUID Generator
# ─────────────────────────────────────────────

def generate_uuid() -> dict[str, Any]:
    """Generate a random UUID (version 4).

    Returns:
        Consistent response with uuid field.

    Example:
        >>> generate_uuid()
        {"success": True, "data": {"uuid": "550e8400-e29b-41d4-a716-446655440000"}}
    """
    return ToolResponse.ok(uuid=str(uuid.uuid4()))
