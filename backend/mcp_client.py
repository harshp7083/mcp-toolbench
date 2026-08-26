"""
MCP Client.

This wraps the official MCP Python SDK's ClientSession so the rest of the
backend doesn't need to know anything about stdio transports, JSON-RPC, or
session lifecycles. It exposes two simple async methods:

    await mcp_client.list_tools()        -> tools in Anthropic's tool schema
    await mcp_client.call_tool(name, args) -> string result

The MCP server itself lives in mcp_server.py and is launched as a subprocess
over stdio, which is the standard way MCP servers run locally.
"""

import sys
from contextlib import AsyncExitStack
from pathlib import Path
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class MCPClient:
    def __init__(self):
        self.session: ClientSession | None = None
        self._exit_stack = AsyncExitStack()
        self._connected = False

    @property
    def connected(self) -> bool:
        return self._connected

    async def connect(self):
        """Launch the local MCP server as a subprocess and open a session."""
        server_script = str(Path(__file__).parent / "mcp_server.py")
        server_params = StdioServerParameters(
            command=sys.executable,
            args=[server_script],
        )

        try:
            read_stream, write_stream = await self._exit_stack.enter_async_context(
                stdio_client(server_params)
            )
            self.session = await self._exit_stack.enter_async_context(
                ClientSession(read_stream, write_stream)
            )
            await self.session.initialize()
            self._connected = True
        except Exception as e:
            # If the MCP server can't be started (missing dependency, bad
            # path, etc.), don't crash the whole API — just run without
            # tools and let llm_service handle that gracefully.
            self._connected = False
            print(f"[mcp_client] Failed to connect to MCP server: {e}", file=sys.stderr)

    async def list_tools(self) -> list[dict[str, Any]]:
        """Return tools in the shape Anthropic's Messages API expects."""
        if not self._connected or self.session is None:
            return []
        result = await self.session.list_tools()
        return [
            {
                "name": tool.name,
                "description": tool.description or "",
                "input_schema": tool.inputSchema,
            }
            for tool in result.tools
        ]

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> str:
        """Invoke a tool by name and return its output as a plain string."""
        if not self._connected or self.session is None:
            return "Error: MCP server is not connected."
        try:
            result = await self.session.call_tool(name, arguments)
            parts = []
            for block in result.content:
                if hasattr(block, "text"):
                    parts.append(block.text)
            return "\n".join(parts) if parts else "(tool returned no content)"
        except Exception as e:
            return f"Error calling tool '{name}': {e}"

    async def close(self):
        await self._exit_stack.aclose()
        self._connected = False


# A single shared instance used across the app's lifespan (see main.py).
mcp_client = MCPClient()
