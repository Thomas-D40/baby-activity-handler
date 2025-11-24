# Baby Activity Tracker Project

## Goal
Create a system to track baby activities using natural language (voice/chat) via an Agent and MCP Server architecture.

## Architecture & Stack
1.  **Core API**: Python (FastAPI).
2.  **MCP Server**: Python (using MCP SDK) - *To keep the stack unified*.
3.  **Frontend**: Next.js (React) with TailwindCSS.
    - Feature: Voice-to-text input.

## Repository Strategy
- **Monorepo**: All components in one repository for easier development and context sharing.

## Todo
- [ ] **Setup**
    - [x] Define Tech Stack
    - [x] Initialize Git Repository
    - [x] Create Monorepo Structure (`backend`, `frontend`, `mcp-server`)
- [ ] **Core API (Python/FastAPI)**
    - [ ] Setup virtual environment & install dependencies
    - [ ] Design Database Schema (Babies, Activities)
    - [ ] Implement CRUD Endpoints
- [ ] **MCP Server (Python)**
    - [ ] Setup MCP SDK
    - [ ] Create Tools for Agent (Get Baby, Add Activity)
- [ ] **Frontend (Next.js)**
    - [ ] Initialize Next.js project
    - [ ] Create Chat Interface
    - [ ] Implement Voice-to-Text (Web Speech API or Whisper)

