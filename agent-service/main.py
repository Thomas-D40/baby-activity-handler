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
    print("[*] Starting Agent Service...")
    try:
        # Connect to MCP server via SSE (Server-Sent Events)
        # Make sure the MCP server is running on port 8001 before starting this service
        await initialize_mcp_client("http://localhost:8001/sse")
        print("[OK] MCP Client initialized")
    except Exception as e:
        print(f"[ERROR] Failed to initialize MCP Client: {e}")
        print("[INFO] Make sure the MCP server is running on port 8001")
        raise

    yield

    # Shutdown: Disconnect MCP client
    print("[*] Shutting down Agent Service...")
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

                print(f"[TOOL] Calling tool: {tool_name} with args: {tool_args}")

                try:
                    # Call MCP server tool
                    function_response = await mcp.call_tool(tool_name, tool_args)
                    print(f"[OK] Tool response: {function_response}")
                except Exception as e:
                    function_response = f"Error calling tool: {str(e)}"
                    print(f"[ERROR] Tool error: {e}")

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
        print(f"[ERROR] Error: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)
