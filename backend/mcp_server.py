"""
A tiny self-contained MCP server.

This runs as a separate process, speaking the Model Context Protocol over
stdio. The FastAPI backend (see mcp_client.py) launches this as a subprocess
and talks to it whenever the LLM decides it needs a tool.

We keep the tools deliberately simple and dependency-free so the whole
assignment can run without any external services:

  - get_current_time(timezone): live clock data the LLM has no other way to know
  - list_directory(path): browse the local filesystem
  - read_text_file(path): read a local file's contents

You could swap this out for any "real" community MCP server (e.g. an SQLite
browser or a web-search server) without changing anything in mcp_client.py or
llm_service.py — that's the whole point of the protocol being a standard.
"""

from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("simple-tools-server")

# Restrict filesystem tools to one safe sandbox directory so the LLM can't
# wander around the whole disk.
SANDBOX_DIR = Path(__file__).parent / "sandbox"
SANDBOX_DIR.mkdir(exist_ok=True)


@mcp.tool()
def get_current_time(timezone: str = "UTC") -> str:
    """Get the current date and time in a given IANA timezone (e.g. 'UTC',
    'America/New_York', 'Asia/Kolkata')."""
    try:
        tz = ZoneInfo(timezone)
    except Exception:
        return f"Unknown timezone '{timezone}'. Try an IANA name like 'Asia/Kolkata'."
    now = datetime.now(tz)
    return now.strftime(f"%Y-%m-%d %H:%M:%S %Z (timezone: {timezone})")


@mcp.tool()
def list_directory(path: str = ".") -> str:
    """List files and folders inside the sandbox directory. Path is relative
    to the sandbox root."""
    target = (SANDBOX_DIR / path).resolve()
    if SANDBOX_DIR.resolve() not in target.parents and target != SANDBOX_DIR.resolve():
        return "Error: path escapes the sandbox directory."
    if not target.exists():
        return f"Error: '{path}' does not exist."
    entries = sorted(p.name + ("/" if p.is_dir() else "") for p in target.iterdir())
    return "\n".join(entries) if entries else "(empty directory)"


@mcp.tool()
def read_text_file(path: str) -> str:
    """Read the contents of a text file inside the sandbox directory. Path is
    relative to the sandbox root."""
    target = (SANDBOX_DIR / path).resolve()
    if SANDBOX_DIR.resolve() not in target.parents and target != SANDBOX_DIR.resolve():
        return "Error: path escapes the sandbox directory."
    if not target.exists() or not target.is_file():
        return f"Error: '{path}' is not a readable file."
    try:
        return target.read_text(encoding="utf-8")[:4000]
    except Exception as e:
        return f"Error reading file: {e}"


if __name__ == "__main__":
    mcp.run(transport="stdio")
