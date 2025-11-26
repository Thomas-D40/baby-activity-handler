# Implementation Plan - Baby Activity Tracker MVP

## Phase 1: Core Integration (PRIORITY)

### 1.1 MCP Client Integration in Agent Service
**Goal**: Replace MOCK implementations with real MCP Client SDK connection

**Tasks:**

- [ ] **Install MCP Client SDK**
  ```powershell
  cd agent-service
  .\.venv\Scripts\pip install mcp
  ```

- [ ] **Create MCP Client Wrapper** (`agent-service/mcp_client.py`)
  - Initialize MCP client connection to server
  - Handle stdio/SSE transport
  - List available tools from MCP server
  - Execute tool calls
  - Error handling and logging

- [ ] **Refactor main.py**
  - Remove MOCK `execute_tool()` function (lines 100-116)
  - Remove hardcoded `tools` array (lines 40-98)
  - Initialize MCP client on startup
  - Dynamically fetch tools from MCP server
  - Convert MCP server tool schemas to OpenAI function format
  - Route tool calls through MCP client

- [ ] **Update OpenAI Model**
  - Change from `gpt-4o` to `gpt-4o-mini` (line 128)
  - Update system prompt if needed

- [ ] **Test End-to-End Flow**
  - Start all services (backend, mcp-server, agent-service)
  - Test chat interface calling agent-service
  - Verify agent-service → MCP server → backend communication
  - Test tool calling (getBabies, addActivity)

**Files to modify:**
- `agent-service/requirements.txt` - Add `mcp`
- `agent-service/mcp_client.py` - NEW FILE
- `agent-service/main.py` - Major refactor

**Estimated time**: 4-6 hours

---

### 1.2 Backend Query Parameters & Filtering
**Goal**: Add filtering capabilities to existing endpoints

**Tasks:**

- [ ] **Add Baby Search by Name**
  - Modify `GET /babies/` endpoint
  - Add optional `name` query parameter
  - Return filtered results (case-insensitive search)

  ```python
  @app.get("/babies/", response_model=List[schemas.Baby])
  def read_babies(
      name: Optional[str] = None,
      skip: int = 0,
      limit: int = 100,
      db: Session = Depends(get_db)
  ):
      query = db.query(models.Baby)
      if name:
          query = query.filter(models.Baby.name.ilike(f"%{name}%"))
      return query.offset(skip).limit(limit).all()
  ```

- [ ] **Add Activity Filtering**
  - Modify `GET /activities/` endpoint
  - Add optional `baby_id` query parameter
  - Add optional `date` query parameter (YYYY-MM-DD format)
  - Add optional `start_date` and `end_date` for range queries

  ```python
  from datetime import datetime, date as date_type
  from typing import Optional

  @app.get("/activities/", response_model=List[schemas.Activity])
  def read_activities(
      baby_id: Optional[int] = None,
      date: Optional[str] = None,
      start_date: Optional[str] = None,
      end_date: Optional[str] = None,
      skip: int = 0,
      limit: int = 100,
      db: Session = Depends(get_db)
  ):
      query = db.query(models.Activity)

      if baby_id:
          query = query.filter(models.Activity.baby_id == baby_id)

      if date:
          target_date = datetime.strptime(date, "%Y-%m-%d").date()
          query = query.filter(func.date(models.Activity.start_time) == target_date)

      if start_date:
          query = query.filter(models.Activity.start_time >= datetime.strptime(start_date, "%Y-%m-%d"))

      if end_date:
          query = query.filter(models.Activity.start_time <= datetime.strptime(end_date, "%Y-%m-%d"))

      return query.offset(skip).limit(limit).all()
  ```

- [ ] **Update MCP Server Tools**
  - Update `get_babies()` to support name search
  - Add new tool `get_activities(baby_id, date)` if needed
  - Update tool descriptions for LLM clarity

- [ ] **Test Endpoints**
  - Test `/babies/?name=thomas`
  - Test `/activities/?baby_id=1`
  - Test `/activities/?date=2024-11-26`
  - Test `/activities/?baby_id=1&start_date=2024-11-01&end_date=2024-11-30`

**Files to modify:**
- `backend/main.py` - Update endpoints
- `mcp-server/server.py` - Update tools (optional)

**Estimated time**: 2-3 hours

---

### 1.3 MCP Server Process Management
**Goal**: Ensure MCP server runs properly with agent-service

**Tasks:**

- [ ] **Update start_services.ps1**
  - Add MCP server startup
  - Handle stdio/SSE transport configuration
  - Proper process management

- [ ] **Alternative: SSE Transport**
  - Consider using SSE transport instead of stdio for easier debugging
  - Update MCP server to support SSE
  - Update agent-service MCP client config

**Files to modify:**
- `start_services.ps1`
- `mcp-server/server.py` (if using SSE)

**Estimated time**: 1-2 hours

---

## Phase 2: Frontend Features

### 2.1 Voice Recognition
**Goal**: Add voice-to-text input using Web Speech API

**Tasks:**

- [ ] **Create Voice Input Component** (`frontend/app/components/VoiceInput.tsx`)
  - Use Web Speech API (`webkitSpeechRecognition`)
  - Record button UI
  - Real-time transcription display
  - Integrate with chat interface

- [ ] **Browser Compatibility**
  - Add feature detection
  - Fallback UI for unsupported browsers
  - Test in Chrome, Edge

**Files to create:**
- `frontend/app/components/VoiceInput.tsx`

**Files to modify:**
- `frontend/app/components/ChatInterface.tsx`

**Estimated time**: 3-4 hours

---

### 2.2 Dashboard
**Goal**: Activity analytics and visualization

**Tasks:**

- [ ] **Install Chart Library**
  ```powershell
  cd frontend
  npm install recharts
  ```

- [ ] **Create Dashboard Route** (`frontend/app/dashboard/page.tsx`)
  - Layout with baby selector
  - Today's activity summary
  - Activity timeline chart
  - Activity type breakdown (pie/bar chart)

- [ ] **Create Dashboard API Client**
  - Fetch from backend directly (bypass agent-service)
  - `GET /babies/`
  - `GET /activities?baby_id={id}&date={date}`

- [ ] **Dashboard Components**
  - `DashboardLayout.tsx`
  - `ActivityTimeline.tsx`
  - `ActivitySummary.tsx`
  - `BabySelector.tsx`

**Files to create:**
- `frontend/app/dashboard/page.tsx`
- `frontend/app/components/dashboard/*`

**Estimated time**: 6-8 hours

---

### 2.3 Admin Panel
**Goal**: Manage babies and activities

**Tasks:**

- [ ] **Create Admin Route** (`frontend/app/admin/page.tsx`)
  - Baby management (CRUD)
  - Manual activity logging
  - Activity type management (future: for RAG)

- [ ] **Admin Components**
  - Baby form (add/edit)
  - Activity form (add/edit)
  - Data tables with actions

**Files to create:**
- `frontend/app/admin/page.tsx`
- `frontend/app/components/admin/*`

**Estimated time**: 4-6 hours

---

## Phase 3: Future Enhancements

### 3.1 RAG Database for Activity Types
**Goal**: Improve LLM understanding of activity types

**Tasks:**

- [ ] **Install Chroma**
  ```powershell
  cd agent-service
  .\.venv\Scripts\pip install chromadb
  ```

- [ ] **Create Activity Type Collection**
  - Define activity type schemas
  - Descriptions, examples, common phrases
  - Embed into Chroma

- [ ] **Integrate with Agent Service**
  - Query RAG on user input
  - Provide context to LLM
  - Improve activity type classification

**Estimated time**: 4-6 hours

---

### 3.2 Advanced Analytics
- Activity pattern detection
- Sleep/feeding schedules
- Recommendations based on patterns
- Export to PDF/CSV

**Estimated time**: 8-10 hours

---

### 3.3 Multi-User Support
- Authentication (NextAuth.js)
- User-specific babies
- Shared access (family members)

**Estimated time**: 6-8 hours

---

## Testing Strategy

### Unit Tests
- [ ] Backend endpoints (pytest)
- [ ] MCP server tools (pytest)
- [ ] Agent service (pytest)

### Integration Tests
- [ ] End-to-end flow (chat → agent → MCP → backend)
- [ ] Dashboard data fetching
- [ ] Voice input

### Manual Testing Checklist
- [ ] Chat interface works
- [ ] Voice recognition works (Chrome/Edge)
- [ ] Dashboard displays activities
- [ ] Admin panel CRUD operations
- [ ] All services start cleanly

---

## Performance Considerations

- **LLM Cost**: gpt-4o-mini keeps costs low (~$0.15/$0.60 per 1M tokens)
- **Database**: SQLite sufficient for MVP (single user)
- **Caching**: Consider caching baby list in agent-service
- **Rate Limiting**: Add if needed for OpenAI API

---

## Deployment (Future)

- **Backend**: Docker container or Railway/Fly.io
- **Frontend**: Vercel or Netlify
- **MCP Server**: Background process on same host as agent-service
- **Database**: Migrate to PostgreSQL for production
- **Environment Variables**: Use secrets management

---

## Success Criteria for MVP

✅ User can chat with LLM to log activities
✅ Voice input works in browser
✅ Activities stored in database
✅ Dashboard shows daily activity summary
✅ Admin panel allows manual activity entry
✅ All services run with `start_services.ps1`
✅ Total cost < $5/month for moderate usage (gpt-4o-mini)
