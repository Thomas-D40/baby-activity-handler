# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Baby Activity Tracker - A voice-enabled baby activity tracking system using an AI Agent architecture with OpenAI (gpt-4o-mini) and MCP (Model Context Protocol) Server.

## Architecture

This is a **monorepo** with **separation of concerns** across four services:

### 1. Frontend (Port 3000): Next.js 16 + React 19 + TypeScript
   - **Chat Interface**: Voice-to-text + conversational UI
   - **Dashboard**: Activity analytics and visualizations
   - **Admin Panel**: Manage activity types, baby profiles
   - Uses Next.js App Router (`app/` directory)
   - TailwindCSS v4 for styling
   - Web Speech API for voice recognition
   - Calls Agent Service at `http://localhost:8002/chat`
   - Can call Backend directly for dashboard raw data

### 2. Agent Service (Port 8002): Python FastAPI + OpenAI + MCP Client
   - **Purpose**: LLM orchestration layer with MCP client integration
   - **LLM**: OpenAI gpt-4o-mini (cost-effective for MVP)
   - **Responsibilities**:
     - Manage conversation history and context
     - Integrate with MCP Server as a client
     - Handle tool calling orchestration
     - Server-side API key management (security)
   - CORS enabled for frontend
   - **Current State**: Uses MOCK tool implementations (needs MCP Client integration)

### 3. MCP Server: Python with MCP SDK
   - **Purpose**: Tool provider that bridges LLM capabilities to Backend API
   - **Communication**: stdio/SSE (not HTTP) - consumed by Agent Service
   - **Tools exposed**:
     - `get_babies()` - List all babies
     - `add_activity(baby_name, activity_type, details)` - Log activity
   - Communicates with Backend via httpx
   - **Only component allowed to call Backend API** (single source of truth)

### 4. Backend (Port 8000): Python FastAPI + SQLAlchemy
   - **Purpose**: Pure data persistence layer
   - SQLite database (`baby_tracker.db`)
   - Models: Baby, Activity
   - REST API for CRUD operations
   - **Consumers**: MCP Server (primary), Frontend Dashboard (read-only)

## Service Communication Flow

```
┌─────────────────────────────────────┐
│      Frontend (Next.js)             │
│  ┌──────────┐    ┌──────────────┐   │
│  │  Chat +  │    │  Dashboard   │   │
│  │  Voice   │    │  + Admin     │   │
│  └────┬─────┘    └──────┬───────┘   │
│       │                 │           │
│       │ HTTP            │ HTTP      │
└───────┼─────────────────┼────────── ┘
        │                 │
    ┌───▼─────────────────▼────────┐
    │   Agent Service (Port 8002)  │
    │   - MCP Client               │
    │   - OpenAI gpt-4o-mini       │
    │   - Conversation Management  │
    └─────────┬────────────┬───────┘
              │            │
         MCP  │            │ HTTP
         Protocol          │ (Dashboard only)
              │            │
    ┌─────────▼────┐   ┌───▼──────────┐
    │ MCP Server   │   │   Backend    │
    │ (stdio/SSE)  │   │   (FastAPI)  │
    │              │   │              │
    │ Tools:       │   │  REST API    │
    │ - get_babies │   │  + SQLite    │
    │ - add_activity   └──────────────┘
    └──────┬───────┘
           │ HTTP
           └──────────────────┘
```

## Why This Architecture?

**Separation of Concerns:**
- Frontend: Presentation layer only
- Agent Service: LLM orchestration + business logic
- MCP Server: Tool definitions + API gateway
- Backend: Data persistence

**Benefits:**
- API keys stay server-side (secure)
- Easy to swap LLM providers (only change agent-service)
- MCP Server reusable by multiple agents
- Dashboard can query Backend directly for raw data (no LLM overhead)
- Clear responsibility boundaries

## Development Commands

### Initial Setup

**Backend:**
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
```

**Agent Service:**
```powershell
cd agent-service
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
```

**MCP Server:**
```powershell
cd mcp-server
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
```

**Frontend:**
```powershell
cd frontend
npm install
```

### Running Services

**All services at once (Windows PowerShell):**
```powershell
.\start_services.ps1
```

**Individual services:**

Backend:
```powershell
cd backend
.\.venv\Scripts\uvicorn main:app --reload --port 8000
```

Agent Service:
```powershell
cd agent-service
.\.venv\Scripts\uvicorn main:app --reload --port 8002
```

Frontend:
```powershell
cd frontend
npm run dev
```

MCP Server (standalone):
```powershell
cd mcp-server
.\.venv\Scripts\python server.py
```

### Frontend Commands

- `npm run dev` - Start development server (port 3000)
- `npm run build` - Build for production
- `npm start` - Start production server
- `npm run lint` - Run ESLint

### Python Environment

All Python services use virtual environments (`.venv`). Always activate before running:
```powershell
.\.venv\Scripts\activate
```

## Database

- **Type**: SQLite
- **Location**: `backend/baby_tracker.db`
- **Auto-created**: Yes (via SQLAlchemy on first run)

**Schema:**
- `babies`: id, name, dob
- `activities`: id, baby_id, type, start_time, end_time, details

## Key Files

- [backend/main.py](backend/main.py) - Core API endpoints
- [backend/models.py](backend/models.py) - SQLAlchemy models
- [backend/database.py](backend/database.py) - Database configuration
- [agent-service/main.py](agent-service/main.py) - OpenAI agent with function calling
- [mcp-server/server.py](mcp-server/server.py) - MCP tools implementation
- [frontend/app/components/ChatInterface.tsx](frontend/app/components/ChatInterface.tsx) - Main chat UI (if exists)
- [start_services.ps1](start_services.ps1) - PowerShell startup script

## Environment Variables

**Agent Service requires:**
- `OPENAI_API_KEY` - OpenAI API key (in `.env` file)

## Current State & Implementation Status

**✅ Implemented:**
- Backend CRUD API with SQLAlchemy (basic endpoints)
- MCP Server with tools (`get_babies`, `add_activity`)
- Frontend chat interface (calling agent-service)
- Agent Service structure with OpenAI SDK

**⚠️ In Progress / Needs Work:**
- **Agent Service**: Currently uses MOCK implementations (see [agent-service/main.py:100-116](agent-service/main.py#L100-L116))
  - Needs MCP Client SDK integration to connect to MCP Server
  - Should use gpt-4o-mini (currently using gpt-4o)
- **Backend**: Missing query parameters for filtering
  - No `/babies?name={name}` endpoint
  - No `/activities?baby_id={id}&date={date}` filtering
- **Frontend**: Dashboard and admin panel not implemented
- **Voice Recognition**: Not yet integrated

## Roadmap to MVP

**Phase 1: Core Integration (Priority)**
1. Integrate MCP Client SDK in agent-service
2. Remove MOCK implementations
3. Connect agent-service → MCP Server → Backend
4. Switch to gpt-4o-mini
5. Enhance backend with query parameters

**Phase 2: Frontend Features**
6. Add Web Speech API for voice input
7. Build dashboard with activity visualizations
8. Add admin panel for baby/activity management

**Phase 3: Future Enhancements**
9. RAG database (Chroma) for activity type definitions
10. Advanced analytics and reporting
11. Multi-user support / authentication

## Coding Guidelines

**Python:**
- Use type hints
- Follow PEP 8
- Use Pydantic for validation
- Keep functions small and focused

**TypeScript/Frontend:**
- Use functional components
- TypeScript strict mode
- TailwindCSS for styling
- Meaningful variable names

## API Endpoints

**Backend (localhost:8000):**
- `GET /babies/` - List all babies
- `POST /babies/` - Create baby
- `GET /babies/{baby_id}` - Get baby by ID
- `POST /babies/{baby_id}/activities/` - Log activity for baby
- `GET /activities/` - List all activities

**Agent Service (localhost:8002):**
- `POST /chat` - Chat endpoint with OpenAI function calling
  - Request: `{"messages": [{"role": "user", "content": "..."}]}`
  - Response: `{"role": "assistant", "content": "..."}`

## Windows-Specific Notes

- Uses PowerShell scripts (`.ps1`)
- Port killing: `start_services.ps1` kills processes on ports 8000, 8002, 3000 before starting
- Virtual environment activation: `.\.venv\Scripts\activate`
