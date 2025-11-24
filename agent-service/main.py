import os
import json
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from openai import OpenAI
from dotenv import load_dotenv
import requests
from fastapi.middleware.cors import CORSMiddleware

load_dotenv()

app = FastAPI()

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for now
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

CORE_API_URL = "http://localhost:8000"
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

if not OPENAI_API_KEY:
    print("WARNING: OPENAI_API_KEY not found in environment variables.")

client = OpenAI(api_key=OPENAI_API_KEY)

class Message(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    messages: List[Message]

# Tools definitions
tools = [
    {
        "type": "function",
        "function": {
            "name": "getBabies",
            "description": "Get a list of all babies being tracked",
            "parameters": {
                "type": "object",
                "properties": {},
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "addBaby",
            "description": "Add a new baby to the tracker",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "The name of the baby",
                    },
                    "dob": {
                        "type": "string",
                        "description": "Date of birth if provided",
                    },
                },
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "addActivity",
            "description": "Log an activity for a specific baby",
            "parameters": {
                "type": "object",
                "properties": {
                    "babyName": {
                        "type": "string",
                        "description": "The name of the baby",
                    },
                    "activityType": {
                        "type": "string",
                        "description": "The type of activity (sleep, eat, diaper, etc.)",
                    },
                    "details": {
                        "type": "string",
                        "description": "Any extra details",
                    },
                },
                "required": ["babyName", "activityType"],
            },
        },
    },
]

def execute_tool(tool_call):
    name = tool_call.function.name
    args = json.loads(tool_call.function.arguments)

    if name == "getBabies":
        # MOCK: Return fake babies
        return "Tracked babies: Thomas (Mock), Sarah (Mock)"

    elif name == "addBaby":
        # MOCK: Pretend to add baby
        return f"Added baby {args.get('name')}! (Mock)"

    elif name == "addActivity":
        # MOCK: Pretend to log activity
        return f"Logged {args.get('activityType')} for {args.get('babyName')}! (Mock)"

    return "Unknown tool"

@app.post("/chat")
async def chat(request: ChatRequest):
    try:
        # Prepare messages for OpenAI
        messages = [{"role": "system", "content": f"You are a helpful and caring Baby Activity Tracker assistant. You help parents track their baby's activities like sleeping, eating, and diaper changes. Always be warm, concise, and confirming. Current time: {os.popen('date /t').read().strip()}"}]
        for msg in request.messages:
            messages.append({"role": msg.role, "content": msg.content})

        # First call to LLM
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=messages,
            tools=tools,
            tool_choice="auto",
        )

        response_message = response.choices[0].message
        messages.append(response_message)

        # Check if tool call is needed
        if response_message.tool_calls:
            for tool_call in response_message.tool_calls:
                function_response = execute_tool(tool_call)
                messages.append({
                    "tool_call_id": tool_call.id,
                    "role": "tool",
                    "name": tool_call.function.name,
                    "content": function_response,
                })
            
            # Second call to LLM to get final response
            second_response = client.chat.completions.create(
                model="gpt-4o",
                messages=messages,
            )
            return {"role": "assistant", "content": second_response.choices[0].message.content}
        
        return {"role": "assistant", "content": response_message.content}

    except Exception as e:
        print(f"Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)
