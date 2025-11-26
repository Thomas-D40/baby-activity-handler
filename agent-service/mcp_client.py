"""
MCP Client wrapper for connecting to the MCP Server.
"""

import asyncio
import json
from typing import List, Dict, Any, Optional
from mcp import ClientSession
from mcp.client.sse import sse_client


class MCPClientWrapper:
    """Wrapper for MCP Client to communicate with MCP Server."""

    def __init__(self, server_url: str = "http://localhost:8001/sse"):
        """
        Initialize MCP Client.

        Args:
            server_url: URL of the MCP server SSE endpoint (default: http://localhost:8001/sse)
        """
        self.server_url = server_url
        self.session: Optional[ClientSession] = None
        self._read = None
        self._write = None
        self._sse_context = None

    async def connect(self):
        """Connect to the MCP Server via SSE (Server-Sent Events)."""
        # Create SSE client connection (it's an async context manager)
        # SSE is HTTP-based, making it easier to debug than stdio
        self._sse_context = sse_client(self.server_url)
        self._read, self._write = await self._sse_context.__aenter__()
        self.session = ClientSession(self._read, self._write)

        # Initialize the session
        await self.session.initialize()

        print(f"[OK] Connected to MCP Server via SSE: {self.server_url}")

    async def list_tools(self) -> List[Dict[str, Any]]:
        """
        List all available tools from the MCP Server.

        Returns:
            List of tool definitions in MCP format
        """
        if not self.session:
            raise RuntimeError("MCP Client not connected. Call connect() first.")

        response = await self.session.list_tools()
        return response.tools

    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """
        Call a tool on the MCP Server.

        Args:
            tool_name: Name of the tool to call
            arguments: Dictionary of arguments for the tool

        Returns:
            Tool execution result as a string
        """
        if not self.session:
            raise RuntimeError("MCP Client not connected. Call connect() first.")

        response = await self.session.call_tool(tool_name, arguments)

        # Extract content from response
        if response.content:
            # MCP returns a list of content items
            return "\n".join([item.text for item in response.content if hasattr(item, 'text')])

        return "No response from tool"

    async def disconnect(self):
        """Disconnect from the MCP Server."""
        if self._sse_context:
            await self._sse_context.__aexit__(None, None, None)
            self._sse_context = None
        if self.session:
            self.session = None
        print("[*] Disconnected from MCP Server")

    def mcp_tools_to_openai_format(self, mcp_tools: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Convert MCP tool definitions to OpenAI function calling format.

        Args:
            mcp_tools: List of MCP tool definitions

        Returns:
            List of OpenAI function definitions
        """
        openai_tools = []

        for tool in mcp_tools:
            # MCP tool structure:
            # {
            #   "name": "get_babies",
            #   "description": "Get a list of all babies",
            #   "inputSchema": {
            #     "type": "object",
            #     "properties": {...},
            #     "required": [...]
            #   }
            # }

            openai_tool = {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description or "",
                    "parameters": tool.inputSchema if hasattr(tool, 'inputSchema') else {
                        "type": "object",
                        "properties": {}
                    }
                }
            }

            openai_tools.append(openai_tool)

        return openai_tools


# Global instance (will be initialized on startup)
mcp_client: Optional[MCPClientWrapper] = None


async def get_mcp_client() -> MCPClientWrapper:
    """Get the global MCP client instance."""
    global mcp_client
    if mcp_client is None:
        raise RuntimeError("MCP Client not initialized")
    return mcp_client


async def initialize_mcp_client(server_url: str = "http://localhost:8001/sse"):
    """
    Initialize the global MCP client.

    Args:
        server_url: URL of the MCP server SSE endpoint (default: http://localhost:8001/sse)
    """
    global mcp_client
    mcp_client = MCPClientWrapper(server_url)
    await mcp_client.connect()
    return mcp_client
