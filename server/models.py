"""
Pydantic Validation Models
==========================

WHY THIS FILE EXISTS:
    Pydantic models enforce type safety at the boundary between
    user input and business logic.  If a user sends "abc" as a
    number or "modulus" as an operation, Pydantic will reject it
    with a clear, human-readable error — *before* the tool runs.

HOW IT CONNECTS TO MCP:
    The MCP server (server.py) validates incoming arguments by
    constructing these models.  If validation fails, the server
    returns a structured error response instead of crashing.

EDUCATIONAL NOTE:
    In production MCP servers you might let FastMCP auto-generate
    schemas from function signatures.  Here we use explicit models
    so students can see exactly what validation looks like.
"""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, field_validator


# ─────────────────────────────────────────────
# Calculator Input
# ─────────────────────────────────────────────

class Operation(str, Enum):
    """Supported arithmetic operations.

    Using an Enum ensures only valid operations are accepted.
    Any other value triggers a Pydantic validation error.
    """

    ADD = "add"
    SUBTRACT = "subtract"
    MULTIPLY = "multiply"
    DIVIDE = "divide"


class CalculatorInput(BaseModel):
    """Validated input for the calculator tool.

    Attributes:
        a: First operand (any real number).
        b: Second operand (any real number).
        operation: One of add, subtract, multiply, divide.
    """

    a: float = Field(..., description="First number")
    b: float = Field(..., description="Second number")
    operation: Operation = Field(
        ...,
        description="Arithmetic operation: add, subtract, multiply, or divide",
    )


# ─────────────────────────────────────────────
# Weather Input
# ─────────────────────────────────────────────

class WeatherInput(BaseModel):
    """Validated input for the weather tool.

    Attributes:
        city: Name of the city to look up weather for.
    """

    city: str = Field(
        ...,
        min_length=1,
        description="City name to look up weather for",
    )

    @field_validator("city")
    @classmethod
    def normalize_city(cls, value: str) -> str:
        """Strip whitespace and title-case the city name.

        This ensures 'jaipur', 'JAIPUR', and 'Jaipur' all match.
        """
        return value.strip().title()


# ─────────────────────────────────────────────
# Consistent Response Wrapper
# ─────────────────────────────────────────────

class ToolResponse(BaseModel):
    """Standardized response wrapper for all tools.

    Every tool returns either:
        {"success": true,  "data": { ... }}
        {"success": false, "error": "..."}

    This consistency makes client-side handling much simpler.
    """

    success: bool
    data: dict[str, Any] | None = None
    error: str | None = None

    @classmethod
    def ok(cls, **data: Any) -> dict[str, Any]:
        """Create a success response."""
        return cls(success=True, data=data).model_dump()

    @classmethod
    def fail(cls, error: str) -> dict[str, Any]:
        """Create an error response."""
        return cls(success=False, error=error).model_dump()
