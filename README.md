# Baby Activity Tracker

A voice-enabled baby activity tracker using an AI Agent architecture.

## Architecture
- **Backend**: Python FastAPI (Port 8000)
- **MCP Server**: Python MCP SDK (Port TBD - runs over stdio or SSE)
- **Frontend**: Next.js (Port 3000)

## Setup

1.  **Backend**:
    ```powershell
    cd backend
    python -m venv .venv
    .\.venv\Scripts\pip install -r requirements.txt
    ```

2.  **MCP Server**:
    ```powershell
    cd mcp-server
    python -m venv .venv
    .\.venv\Scripts\pip install -r requirements.txt
    ```

3.  **Frontend**:
    ```powershell
    cd frontend
    npm install
    ```

## Running

1.  **Backend**:
    ```powershell
    cd backend
    .\.venv\Scripts\uvicorn main:app --reload
    ```

2.  **Frontend**:
    ```powershell
    cd frontend
    npm run dev
    ```
