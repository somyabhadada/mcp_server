"""
Rich Terminal UI Helpers
========================

WHY THIS FILE EXISTS:
    All terminal formatting logic lives here so that client.py
    and chat.py stay focused on MCP communication.
    Changing the look of the CLI only requires editing this file.

USES THE RICH LIBRARY:
    Rich provides colorful, formatted terminal output —
    syntax-highlighted JSON, tables, panels, and styled text.
    This makes the learning experience much more engaging.

NOTE ON WINDOWS COMPATIBILITY:
    We avoid Unicode emoji that can't be encoded in cp1252 (the
    default Windows terminal encoding).  Instead we use ASCII-safe
    symbols combined with Rich styling for visual impact.
"""

from __future__ import annotations

import json
import sys
from typing import Any

from rich.console import Console
from rich.json import JSON as RichJSON
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

# ─────────────────────────────────────────────
# Console Setup (Windows-compatible)
# ─────────────────────────────────────────────
# Force UTF-8 output on Windows to avoid cp1252 encoding errors.
# If that's not available, Rich will gracefully degrade.

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, OSError):
        pass

console = Console(force_terminal=True)


# ─────────────────────────────────────────────
# Banner
# ─────────────────────────────────────────────

def print_banner() -> None:
    """Display the startup banner when the client launches."""
    banner_text = Text()
    banner_text.append("[+] ", style="bold green")
    banner_text.append("MCP Learning Client", style="bold cyan")
    banner_text.append("\n")
    banner_text.append("    Connected to MCP Server via stdio transport", style="dim")

    console.print(Panel(
        banner_text,
        border_style="cyan",
        padding=(1, 2),
    ))


# ─────────────────────────────────────────────
# Tool List
# ─────────────────────────────────────────────

def print_tools(tools: list[dict[str, Any]]) -> None:
    """Display the list of available tools in a formatted table.

    Args:
        tools: List of tool info dicts with 'name' and 'description'.
    """
    table = Table(
        title="Available Tools",
        title_style="bold magenta",
        border_style="bright_blue",
        show_lines=True,
    )
    table.add_column("#", style="bold yellow", justify="center", width=3)
    table.add_column("Tool Name", style="bold green")
    table.add_column("Description", style="white")

    for idx, tool in enumerate(tools, start=1):
        table.add_row(
            str(idx),
            tool.get("name", "unknown"),
            tool.get("description", "No description"),
        )

    console.print()
    console.print(table)
    console.print()


# ─────────────────────────────────────────────
# Tool Info (Stretch Goal)
# ─────────────────────────────────────────────

def print_tool_info(tool: dict[str, Any]) -> None:
    """Display detailed metadata for a single tool.

    This demonstrates MCP's tool discovery: the client can
    inspect tool schemas without executing them.

    Args:
        tool: Tool metadata dict with name, description, inputSchema.
    """
    name = tool.get("name", "unknown")
    description = tool.get("description", "No description")
    schema = tool.get("inputSchema", {})

    info_text = Text()
    info_text.append(f">> {name}\n", style="bold cyan")
    info_text.append(f"\n{description}\n", style="white")
    info_text.append("\nInput Schema:\n", style="bold yellow")

    console.print(Panel(info_text, border_style="bright_blue"))

    if schema:
        console.print(RichJSON(json.dumps(schema, indent=2)))
    else:
        console.print("   [dim]No input parameters required[/dim]")

    console.print()


# ─────────────────────────────────────────────
# Result Display
# ─────────────────────────────────────────────

def print_result(data: str | dict[str, Any]) -> None:
    """Pretty-print a tool response with syntax highlighting.

    Args:
        data: The response data (JSON string or dict).
    """
    # Parse if string
    if isinstance(data, str):
        try:
            parsed = json.loads(data)
        except json.JSONDecodeError:
            # Not valid JSON — show as plain text
            console.print(Panel(
                data,
                title="Response",
                border_style="green",
            ))
            return
    else:
        parsed = data

    # Check for our consistent response format
    if isinstance(parsed, dict) and "success" in parsed:
        if parsed["success"]:
            console.print(Panel(
                RichJSON(json.dumps(parsed.get("data", {}), indent=2)),
                title="[green]SUCCESS[/green]",
                border_style="green",
            ))
        else:
            console.print(Panel(
                f"[bold red]{parsed.get('error', 'Unknown error')}[/bold red]",
                title="[red]ERROR[/red]",
                border_style="red",
            ))
    else:
        # Generic JSON display
        console.print(Panel(
            RichJSON(json.dumps(parsed, indent=2)),
            title="Response",
            border_style="green",
        ))


# ─────────────────────────────────────────────
# Error Display
# ─────────────────────────────────────────────

def print_error(message: str) -> None:
    """Display a styled error message.

    Args:
        message: The error description to display.
    """
    console.print(f"\n[bold red]!! Error:[/bold red] {message}\n")


# ─────────────────────────────────────────────
# Thinking / Status Messages
# ─────────────────────────────────────────────

def print_status(message: str) -> None:
    """Display a status message (e.g., 'Calling tool...').

    Args:
        message: Status text to display.
    """
    console.print(f"[bold yellow]>> {message}[/bold yellow]")


def print_chat_response(message: str) -> None:
    """Display a chat assistant response.

    Args:
        message: The assistant's reply text.
    """
    console.print(Panel(
        message,
        title="[magenta]Assistant[/magenta]",
        border_style="bright_magenta",
        padding=(0, 2),
    ))


# ─────────────────────────────────────────────
# Input Prompts
# ─────────────────────────────────────────────

def get_tool_inputs(tool_name: str) -> dict[str, Any]:
    """Interactively prompt the user for tool-specific inputs.

    Args:
        tool_name: Name of the tool to gather inputs for.

    Returns:
        Dictionary of arguments to pass to the tool.
    """
    inputs: dict[str, Any] = {}

    if tool_name == "calculator":
        console.print("[dim]Enter calculator inputs:[/dim]")
        try:
            inputs["a"] = float(console.input("  [cyan]First number (a):[/cyan] "))
            inputs["b"] = float(console.input("  [cyan]Second number (b):[/cyan] "))
        except ValueError:
            print_error("Numbers must be valid numeric values.")
            return {}
        inputs["operation"] = console.input(
            "  [cyan]Operation (add/subtract/multiply/divide):[/cyan] "
        ).strip().lower()

    elif tool_name == "weather":
        inputs["city"] = console.input("  [cyan]City name:[/cyan] ").strip()

    # current_time, random_quote, uuid_generator -> no inputs needed

    return inputs


# ─────────────────────────────────────────────
# Menu Prompt
# ─────────────────────────────────────────────

def get_menu_choice() -> str:
    """Prompt the user to choose a tool or action.

    Returns:
        The user's input string (lowered, stripped).
    """
    console.print(
        "[bold bright_blue]Choose a tool number, type 'info <name>' for details, "
        "'chat' for AI mode, or 'exit' to quit.[/bold bright_blue]"
    )
    return console.input("[bold]>>> [/bold]").strip().lower()
