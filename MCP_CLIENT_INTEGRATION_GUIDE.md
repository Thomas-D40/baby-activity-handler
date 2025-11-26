# MCP Client Integration Guide

## Overview

This guide shows how to integrate the MCP (Model Context Protocol) Client SDK into the agent-service to connect with the MCP Server.

## Architecture

```
Agent Service (FastAPI)
    ↓
MCP Client SDK (Python)
    ↓ (stdio or SSE transport)
MCP Server (FastMCP)
    ↓ (HTTP)
Backend API (FastAPI)
```

## Implementation Approach

### Option 1: Subprocess with stdio (Recommended for MVP)

The MCP Server runs as a subprocess, communicating via stdin/stdout.

**Pros:**
- Standard MCP communication method
- Isolated process management
- Easy debugging

**Cons:**
- Process management complexity
- Need to handle subprocess lifecycle

### Option 2: SSE Transport

The MCP Server exposes an HTTP SSE endpoint, and the client connects via HTTP.

**Pros:**
- HTTP-based (familiar)
- Easier debugging with network tools
- No subprocess management

**Cons:**
- Less standard for MCP
- Additional port needed

---

## Implementation: MCP Client in Agent Service

### Step 1: Install Dependencies

```powershell
cd agent-service
.\.venv\Scripts\pip install mcp
```

Update `agent-service/requirements.txt`:
```
fastapi
uvicorn
openai
python-dotenv
requests
mcp  # Add this line
```

---

### Step 2: Create MCP Client Wrapper

Create `agent-service/mcp_client.py`:

```python
"""
MCP Client wrapper for connecting to the MCP Server.
"""

import asyncio
import json
from typing import List, Dict, Any, Optional
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class MCPClientWrapper:
    """Wrapper for MCP Client to communicate with MCP Server."""

    def __init__(self, server_script_path: str):
        """
        Initialize MCP Client.

        Args:
            server_script_path: Path to the MCP server script (e.g., "mcp-server/server.py")
        """
        self.server_script_path = server_script_path
        self.session: Optional[ClientSession] = None
        self._read = None
        self._write = None

    async def connect(self):
        """Connect to the MCP Server via stdio."""
        server_params = StdioServerParameters(
            command="python",  # or ".venv/Scripts/python" for virtual env
            args=[self.server_script_path],
            env=None
        )

        # Create stdio client connection
        self._read, self._write = await stdio_client(server_params)
        self.session = ClientSession(self._read, self._write)

        # Initialize the session
        await self.session.initialize()

        print(f"✅ Connected to MCP Server: {self.server_script_path}")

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
        if self.session:
            await self.session.__aexit__(None, None, None)
            self.session = None
            print("❌ Disconnected from MCP Server")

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


async def initialize_mcp_client(server_script_path: str):
    """Initialize the global MCP client."""
    global mcp_client
    mcp_client = MCPClientWrapper(server_script_path)
    await mcp_client.connect()
    return mcp_client
```

---

### Step 3: Refactor main.py

Update `agent-service/main.py`:

```python
import os
import json
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from openai import OpenAI
from dotenv import load_dotenv
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

# Import MCP client
from mcp_client import initialize_mcp_client, get_mcp_client, MCPClientWrapper

load_dotenv()

# Lifespan context manager for startup/shutdown
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage MCP client lifecycle."""
    # Startup: Initialize MCP client
    print("🚀 Starting Agent Service...")
    try:
        await initialize_mcp_client("../mcp-server/server.py")
        print("✅ MCP Client initialized")
    except Exception as e:
        print(f"❌ Failed to initialize MCP Client: {e}")
        raise

    yield

    # Shutdown: Disconnect MCP client
    print("🛑 Shutting down Agent Service...")
    mcp = await get_mcp_client()
    await mcp.disconnect()


app = FastAPI(lifespan=lifespan)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

if not OPENAI_API_KEY:
    print("WARNING: OPENAI_API_KEY not found in environment variables.")

client = OpenAI(api_key=OPENAI_API_KEY)


class Message(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    messages: List[Message]


@app.get("/")
def read_root():
    return {"message": "Agent Service is running", "status": "ok"}


@app.post("/chat")
async def chat(request: ChatRequest, mcp: MCPClientWrapper = Depends(get_mcp_client)):
    try:
        # Get tools from MCP server dynamically
        mcp_tools = await mcp.list_tools()
        openai_tools = mcp.mcp_tools_to_openai_format(mcp_tools)

        # Prepare messages for OpenAI
        messages = [
            {
                "role": "system",
                "content": (
                    "You are a helpful and caring Baby Activity Tracker assistant. "
                    "You help parents track their baby's activities like sleeping, eating, and diaper changes. "
                    "Always be warm, concise, and confirming."
                )
            }
        ]

        for msg in request.messages:
            messages.append({"role": msg.role, "content": msg.content})

        # First call to LLM (with gpt-4o-mini)
        response = client.chat.completions.create(
            model="gpt-4o-mini",  # Changed from gpt-4o
            messages=messages,
            tools=openai_tools,
            tool_choice="auto",
        )

        response_message = response.choices[0].message
        messages.append(response_message)

        # Check if tool call is needed
        if response_message.tool_calls:
            for tool_call in response_message.tool_calls:
                # Execute tool via MCP client
                tool_name = tool_call.function.name
                tool_args = json.loads(tool_call.function.arguments)

                print(f"🔧 Calling tool: {tool_name} with args: {tool_args}")

                try:
                    # Call MCP server tool
                    function_response = await mcp.call_tool(tool_name, tool_args)
                    print(f"✅ Tool response: {function_response}")
                except Exception as e:
                    function_response = f"Error calling tool: {str(e)}"
                    print(f"❌ Tool error: {e}")

                # Add tool response to messages
                messages.append({
                    "tool_call_id": tool_call.id,
                    "role": "tool",
                    "name": tool_name,
                    "content": function_response,
                })

            # Second call to LLM to get final response
            second_response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
            )
            return {"role": "assistant", "content": second_response.choices[0].message.content}

        return {"role": "assistant", "content": response_message.content}

    except Exception as e:
        print(f"❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)
```

---

### Step 4: Update MCP Server (if needed)

The MCP Server (`mcp-server/server.py`) is already correctly structured using FastMCP. Ensure it runs properly:

```python
# mcp-server/server.py (current implementation is correct)
from mcp.server.fastmcp import FastMCP
import httpx

mcp = FastMCP("Baby Activity Tracker")

API_URL = "http://localhost:8000"

@mcp.tool()
async def get_babies() -> str:
    """Get a list of all babies tracked in the system."""
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{API_URL}/babies/")
            response.raise_for_status()
            babies = response.json()
            if not babies:
                return "No babies found."

            result = "Babies:\n"
            for baby in babies:
                result += f"- {baby['name']} (ID: {baby['id']})\n"
            return result
        except Exception as e:
            return f"Error fetching babies: {str(e)}"


@mcp.tool()
async def add_activity(baby_name: str, activity_type: str, details: str = "") -> str:
    """
    Record an activity for a baby.

    Args:
        baby_name: The name of the baby.
        activity_type: The type of activity (e.g., sleep, eat, diaper).
        details: Additional details about the activity.
    """
    async with httpx.AsyncClient() as client:
        try:
            # Find baby by name
            response = await client.get(f"{API_URL}/babies/")
            babies = response.json()
            target_baby = next((b for b in babies if b["name"].lower() == baby_name.lower()), None)

            if not target_baby:
                return f"Baby '{baby_name}' not found. Please create the baby first."

            # Create activity
            payload = {
                "type": activity_type,
                "details": details
            }
            response = await client.post(
                f"{API_URL}/babies/{target_baby['id']}/activities/",
                json=payload
            )
            response.raise_for_status()
            return f"Logged '{activity_type}' for {baby_name}."

        except Exception as e:
            return f"Error adding activity: {str(e)}"


if __name__ == "__main__":
    mcp.run()  # This will run in stdio mode by default
```

---

### Step 5: Update Startup Script

Update `start_services.ps1` to handle the new architecture:

```powershell
function Kill-Port {
    param([int]$port)
    $connections = Get-NetTCPConnection -LocalPort $port -ErrorAction SilentlyContinue
    if ($connections) {
        Write-Host "Killing process on port $port..."
        foreach ($conn in $connections) {
            try {
                Stop-Process -Id $conn.OwningProcess -Force -ErrorAction SilentlyContinue
            } catch {}
        }
    }
}

Write-Host "Cleaning up existing processes..."
Kill-Port 8000 # Backend
Kill-Port 8002 # Agent Service
Kill-Port 3000 # Frontend

Write-Host "Starting Baby Activity Tracker Services..."

# Start Backend (FastAPI)
Write-Host "Starting Backend on port 8000..."
Start-Process -FilePath "backend\.venv\Scripts\uvicorn" -ArgumentList "main:app", "--reload", "--port", "8000" -WorkingDirectory "backend" -WindowStyle Normal

# Wait for backend to start
Start-Sleep -Seconds 3

# Start Agent Service (FastAPI with MCP Client)
# Note: MCP Server will be started as subprocess by agent-service
Write-Host "Starting Agent Service on port 8002..."
Start-Process -FilePath "agent-service\.venv\Scripts\uvicorn" -ArgumentList "main:app", "--reload", "--port", "8002" -WorkingDirectory "agent-service" -WindowStyle Normal

# Wait for agent service to start
Start-Sleep -Seconds 3

# Start Frontend (Next.js)
Write-Host "Starting Frontend on port 3000..."
Start-Process -FilePath "npm" -ArgumentList "run", "dev" -WorkingDirectory "frontend" -WindowStyle Normal

Write-Host ""
Write-Host "✅ Services are running!"
Write-Host "Frontend: http://localhost:3000"
Write-Host "Backend: http://localhost:8000"
Write-Host "Agent Service: http://localhost:8002"
Write-Host ""
Write-Host "MCP Server runs as subprocess of Agent Service (stdio transport)"
```

---

## Testing the Integration

### 1. Start Services

```powershell
.\start_services.ps1
```

### 2. Test MCP Connection

Visit Agent Service health check:
```
http://localhost:8002/
```

Should return: `{"message": "Agent Service is running", "status": "ok"}`

### 3. Test Chat with Tool Calling

Use the frontend or test with curl:

```powershell
curl -X POST http://localhost:8002/chat `
  -H "Content-Type: application/json" `
  -d '{
    "messages": [
      {"role": "user", "content": "What babies are tracked?"}
    ]
  }'
```

Expected flow:
1. Agent Service receives request
2. Fetches tools from MCP Server
3. Calls OpenAI with tools
4. OpenAI responds with tool call
5. Agent Service calls MCP Server tool
6. MCP Server calls Backend API
7. Returns result to OpenAI
8. Final response returned to frontend

### 4. Check Logs

Watch for these log messages:
- `✅ Connected to MCP Server`
- `🔧 Calling tool: get_babies`
- `✅ Tool response: Babies:\n- Thomas (ID: 1)`

---

## Troubleshooting

### Issue: "MCP Client not connected"

**Solution**: Ensure the MCP Server script path is correct in `initialize_mcp_client()`. Use absolute or relative path from agent-service directory.

### Issue: "Module 'mcp' not found"

**Solution**: Install MCP SDK:
```powershell
cd agent-service
.\.venv\Scripts\pip install mcp
```

### Issue: MCP Server subprocess not starting

**Solution**: Check Python executable path. May need to use:
```python
server_params = StdioServerParameters(
    command="../mcp-server/.venv/Scripts/python.exe",  # Full path to venv python
    args=["server.py"],
    env=None
)
```

### Issue: Tool calls failing

**Solution**:
1. Ensure Backend is running (port 8000)
2. Check MCP Server logs
3. Verify Backend endpoints are accessible
4. Test Backend directly: `curl http://localhost:8000/babies/`

---

## Next Steps

After successful integration:

1. ✅ Remove MOCK implementations from old `main.py`
2. ✅ Add more tools to MCP Server (e.g., `get_activities`, `add_baby`)
3. ✅ Enhance Backend with query parameters
4. ✅ Add conversation history management in Agent Service
5. ✅ Add error handling and logging
6. ✅ Test end-to-end flow with Frontend

---

## Alternative: SSE Transport (Future)

If stdio proves problematic, consider SSE transport:

**MCP Server (SSE mode):**
```python
if __name__ == "__main__":
    mcp.run(transport="sse", port=8001)  # Run on port 8001
```

**Agent Service (SSE client):**
```python
from mcp.client.sse import sse_client

async def connect(self):
    server_url = "http://localhost:8001/sse"
    self._read, self._write = await sse_client(server_url)
    self.session = ClientSession(self._read, self._write)
    await self.session.initialize()
```

This adds HTTP overhead but simplifies debugging.

---

## Summary

This integration connects:
- **Agent Service** (LLM orchestrator) ↔ **MCP Server** (tool provider) ↔ **Backend** (data layer)

The MCP Client SDK handles the protocol communication, and you simply:
1. List tools from MCP Server
2. Convert to OpenAI format
3. Execute tool calls via MCP when LLM requests them

This maintains clean separation of concerns and follows MCP best practices.
