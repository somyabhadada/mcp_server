"""
MCP Server Package
==================

This package contains the MCP server implementation:

- server.py  → FastMCP server setup and tool registration
- tools.py   → Pure business logic for each tool (no MCP dependency)
- models.py  → Pydantic models for input validation
- quotes.py  → Hardcoded quote data

The separation ensures that business logic is testable independently
of the MCP framework.
"""
