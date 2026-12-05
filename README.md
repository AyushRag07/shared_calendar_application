# Shared Google Calendar System with Real-Time Conflict Detection & MCP Integration

A multi-user shared Google Calendar application built with **FastAPI**, **MongoDB Atlas**, **Google Calendar API**, **React + Vite**, and a **local stdio Python MCP server** for **Claude Desktop**.

Two Google accounts (User A and User B) collaborate on a single shared Google Calendar with real-time overlap detection, automatic conflict logging, `Asia/Kolkata` (IST) alternative slot suggestions, and natural-language/voice scheduling via Claude Desktop.

---

## 🌐 Live Demo

| Component | URL |
|---|---|
| **Frontend (Vercel)** | https://shared-calendar-application.vercel.app |
| **Backend API (Render)** | https://shared-calendar-application.onrender.com |
| **Backend Health Check** | https://shared-calendar-application.onrender.com/health |

### Documentation & Guides

- **[REVIEWER_GUIDE.md](REVIEWER_GUIDE.md)** — Reviewer walkthrough for signing in with two Google accounts and testing CRUD + conflicts on the live app.
- **[MCP_SETUP.md](MCP_SETUP.md)** — Step-by-step Claude Desktop local `stdio` MCP server setup, configuration, and troubleshooting.
- **[AI_CODE_EVALUATION_REPORT.md](AI_CODE_EVALUATION_REPORT.md)** — AI assistant usage, bugs/edge cases encountered, fixes, and automated test results.

### Try the Application

1. Open the frontend using the Vercel link.
2. Sign in using Google OAuth.
3. Create, view, update, or delete calendar events.
4. Sign in with the second Google account (use an incognito window) to verify shared calendar access.
5. Try creating an overlapping event to see conflict detection and alternative time-slot suggestions.

**Note:** Access to calendar operations requires an authorized Google account. The backend API is hosted separately on Render.

---

## Features

- **Multi-User Google OAuth 2.0 (PKCE):** Two Google accounts authenticate via Google OAuth and share one Google Calendar (`SHARED_CALENDAR_ID`).
- **Event Management (Web UI & MCP):** List, create, update, and delete events with ownership attribution (`created_by`) persisted in MongoDB Atlas.
- **Real-Time Conflict Detection:** Checks proposed start/end windows against all existing timed events before creating or updating an event (ignoring the event itself on updates).
- **Alternative Time Slot Suggestions:** When a conflict occurs, suggests up to 2 conflict-free 30-minute-aligned slots between 9:00 AM and 6:00 PM in `Asia/Kolkata` (`+05:30`), and logs conflicts in MongoDB (`conflict_logs`).
- **React + Vite Frontend:** Monthly calendar grid, upcoming events panel, color-coded user ownership badges, and interactive conflict/alternative-slot resolution modal (no frontend chatbot).
- **Claude Desktop MCP + Skill Integration:** Local stdio Python MCP server (`list_events`, `create_event`, `update_event`, `delete_event`) secured by bearer token (`MCP_API_TOKEN`) and strict `A` / `B` identity selection (`MCP_USER_A_EMAIL`, `MCP_USER_B_EMAIL`), paired with `.agents/skills/calendar-scheduler/SKILL.md` for text and voice dictation (`Win + H`).

---

## Technology Stack

| Layer | Technology |
| :--- | :--- |
| **Backend** | Python 3.10+, FastAPI, Starlette (`SessionMiddleware`), Pydantic, Uvicorn |
| **Database** | MongoDB Atlas (`pymongo.AsyncMongoClient`, `dnspython`) |
| **Calendar API** | Google Calendar API v3 (`google-api-python-client`, `google-auth-oauthlib`) |
| **Frontend** | React 19, Vite 6, `lucide-react` |
| **AI / MCP** | Python `mcp` SDK (`MCPServer` over `stdio`), `httpx`, Claude Desktop |
| **Hosting Targets** | Render (FastAPI backend), Vercel (React frontend) |

---

## Project Folder Structure

```text
sharedcalendar/
├── .agents/
│   └── skills/
│       └── calendar-scheduler/
│           └── SKILL.md               # Claude scheduling & conflict resolution skill
├── backend/
│   ├── auth.py                        # Google OAuth 2.0 + PKCE login, /auth/me, logout
│   ├── calendar_service.py            # Google Calendar v3 API wrapper
│   ├── conflict_engine.py             # Overlap detection (find_conflicts)
│   ├── database.py                    # MongoDB Atlas connection lifecycle
│   ├── main.py                        # FastAPI app, /events & /mcp/events endpoints
│   ├── suggestions.py                 # Asia/Kolkata alternative slot finder
│   ├── tests/                         # Automated unittest unit & integration suite
│   ├── requirements.txt               # Backend Python dependencies
│   └── .env.example                   # Backend environment variable template
├── frontend/
│   ├── src/
│   │   ├── api/calendarApi.js         # Cookie-authenticated fetch wrapper
│   │   ├── components/
│   │   │   ├── CalendarView.jsx       # Monthly grid view
│   │   │   ├── EventModal.jsx         # Create/Edit/Delete + conflict & slot picker
│   │   │   ├── Header.jsx             # Navigation, user badge, refresh, logout
│   │   │   ├── LoginScreen.jsx        # Google OAuth login screen
│   │   │   └── UpcomingList.jsx       # Upcoming/All events sidebar
│   │   ├── utils/dateUtils.js         # Timezone-aware ISO formatting & date helpers
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── .env.example                   # Frontend environment variable template
│   ├── package.json
│   ├── vercel.json                    # SPA rewrite rules for Vercel
│   └── vite.config.js
├── mcp_server/
│   ├── server.py                      # Local stdio MCP server (User A / User B tools)
│   ├── requirements.txt               # MCP server Python dependencies
│   ├── claude_desktop_config.example.json
│   └── .env.example                   # MCP environment variable reference
├── .gitignore
├── AI_CODE_EVALUATION_REPORT.md
├── MCP_SETUP.md
├── README.md
└── REVIEWER_GUIDE.md
```

---

## Architecture Overview

1. **Web Client (`frontend/`)** communicates with **FastAPI (`backend/`)** using HTTP-only signed session cookies (`credentials: "include"`).
2. **FastAPI (`backend/`)** stores OAuth credentials (`users`), event ownership (`event_metadata`), and conflict history (`conflict_logs`) in **MongoDB Atlas**, while reading/writing actual events in **Google Calendar**.
3. **MCP Server (`mcp_server/server.py`)** runs locally under **Claude Desktop** via `stdio`. It never accesses Google Calendar directly and never holds Google client secrets; instead, it forwards authenticated requests (`Authorization: Bearer <MCP_API_TOKEN>` and `X-User-Email`) to FastAPI's `/mcp/events*` endpoints, which reuse the exact same conflict detection, suggestion, and Google Calendar logic.

---

## Prerequisites

- **Python 3.10+** (tested on Python 3.14; Python 3.10+ is required for `str | None` type hints and `zoneinfo`)
- **Node.js 18+** and **npm** (tested on Node v22.14.0 / npm 10.9.2)
- **MongoDB Atlas** cluster and connection string
- **Google Cloud Project** with **Google Calendar API** enabled and OAuth 2.0 Web Client credentials
- **Two Google Accounts** with read/write access to the same shared Google Calendar
- **Claude Desktop** (optional, for AI/MCP scheduling)

---

## MongoDB Atlas Configuration

1. Create a free or shared cluster on [MongoDB Atlas](https://www.mongodb.com/atlas).
2. Create a database user with read/write permissions.
3. Under **Network Access**, allow your local IP (for development) and Render outbound access (`0.0.0.0/0` if using dynamic Render IPs).
4. Copy the `mongodb+srv://...` connection string into `MONGODB_URL` in `backend/.env` and set `DATABASE_NAME` (e.g., `shared_calendar`).
5. Collections used automatically by the app: `users`, `event_metadata`, and `conflict_logs`.

---

## Google OAuth & Shared Calendar Setup

1. Open [Google Cloud Console](https://console.cloud.google.com/) and enable the **Google Calendar API**.
2. Configure the **OAuth consent screen**:
   - Add scopes: `openid`, `userinfo.email`, `userinfo.profile`, `calendar.events`, `calendar.readonly`.
   - If the app is in **Testing** mode, add **both User A and User B email addresses** under **Test users**.
3. Create an **OAuth 2.0 Client ID** (Application type: **Web application**):
   - Add Authorized redirect URI for local dev: `http://127.0.0.1:8000/auth/callback`
   - Later for production, add: `https://<your-render-backend>.onrender.com/auth/callback`
4. Share the target Google Calendar with both Google accounts (with **"Make changes to events"** permission) and copy its Calendar ID into `SHARED_CALENDAR_ID`.

---

## Environment Variables

### Backend (`backend/.env` — see `backend/.env.example`)

| Variable | Description | Local Default / Example |
| :--- | :--- | :--- |
| `MONGODB_URL` | MongoDB Atlas connection string | `mongodb+srv://...` |
| `DATABASE_NAME` | MongoDB database name | `shared_calendar` |
| `SHARED_CALENDAR_ID` | Shared Google Calendar ID | `...group.calendar.google.com` |
| `GOOGLE_CLIENT_ID` | Google OAuth Client ID | `...apps.googleusercontent.com` |
| `GOOGLE_CLIENT_SECRET` | Google OAuth Client Secret | `GOCSPX-...` |
| `GOOGLE_REDIRECT_URI` | OAuth callback URL | `http://127.0.0.1:8000/auth/callback` |
| `SESSION_SECRET` | Secret key for signing session cookies | Long random string |
| `SESSION_COOKIE_SAMESITE` | Cookie `SameSite` policy | `lax` (local) / `none` (prod HTTPS) |
| `SESSION_COOKIE_HTTPS_ONLY` | Cookie `Secure` flag | `false` (local) / `true` (prod HTTPS) |
| `FRONTEND_URL` | Frontend origin for post-login redirect & default CORS | `http://127.0.0.1:5173` |
| `ALLOWED_ORIGINS` | Optional comma-separated CORS origins | Defaults to `FRONTEND_URL` |
| `MCP_API_TOKEN` | Bearer token required by `/mcp/*` endpoints | Long random string |
| `MCP_DEFAULT_USER_EMAIL` | Optional fallback email if `X-User-Email` is omitted | *(optional)* |

### Frontend (`frontend/.env` — see `frontend/.env.example`)

| Variable | Description | Local Value |
| :--- | :--- | :--- |
| `VITE_API_URL` | Base URL of the FastAPI backend | `http://127.0.0.1:8000` |

### MCP Server (passed via Claude Desktop config — see `mcp_server/.env.example`)

| Variable | Description | Local Value |
| :--- | :--- | :--- |
| `BACKEND_URL` | FastAPI backend URL | `http://127.0.0.1:8000` |
| `MCP_API_TOKEN` | Must match `MCP_API_TOKEN` in `backend/.env` | `<same-bearer-token>` |
| `MCP_USER_A_EMAIL` | Registered Google email for User A | `usera@example.com` |
| `MCP_USER_B_EMAIL` | Registered Google email for User B | `userb@example.com` |

---

## Local Setup & Startup

### 1. Backend Setup & Startup

```bash
python3 -m venv env
source env/bin/activate
pip install -r backend/requirements.txt
cp backend/.env.example backend/.env
# Fill in backend/.env with your MongoDB, Google OAuth, SESSION_SECRET, and MCP_API_TOKEN values
```

Start the FastAPI server from inside `backend/` (so `load_dotenv()` finds `backend/.env`):

```bash
cd backend
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

> **Note:** Use `127.0.0.1` consistently for both backend (`127.0.0.1:8000`) and frontend (`127.0.0.1:5173`) locally so browsers treat them as same-site and send `SameSite=Lax` session cookies.

### 2. Frontend Setup & Startup

```bash
cd frontend
npm install
# Create frontend/.env with: VITE_API_URL=http://127.0.0.1:8000
npm run dev
```

Open **`http://127.0.0.1:5173`** in your browser.

---

## API Endpoint Documentation

### Health & Auth

| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | Public | Service status message |
| `GET` | `/health` | Public | Health check (`{"status": "healthy"}`) |
| `GET` | `/auth/login` | Public | Starts Google OAuth + PKCE redirect |
| `GET` | `/auth/callback` | Session OAuth state | Exchanges code, upserts user in MongoDB, sets session cookie, redirects to `FRONTEND_URL` |
| `GET` | `/auth/me` | Session cookie | Returns `{"email", "name"}` for current user |
| `POST` | `/auth/logout` | Session cookie | Clears session cookie |

### Calendar Events (Web App — Session Cookie Auth)

| Method | Path | Description |
| :--- | :--- | :--- |
| `GET` | `/events` | Returns `{"events": [...]}` enriched with `created_by` |
| `POST` | `/events` | Validates timezone-aware `EventInput`; creates event or returns `status: "conflict"` with `conflicts` and `alternatives` |
| `PATCH` | `/events/{event_id}` | Updates event if no conflict with other events, or returns `status: "conflict"` |
| `DELETE` | `/events/{event_id}` | Deletes event from the shared Google Calendar |
| `GET` | `/calendar/test` | Diagnostic endpoint returning `calendar_id`, `total_events`, and `events` |

### Protected MCP Endpoints (Bearer Token + `X-User-Email` Auth)

Requires `Authorization: Bearer <MCP_API_TOKEN>` and `X-User-Email: <registered-google-email>` (or `user_email` query param / `MCP_DEFAULT_USER_EMAIL`):

- `GET /mcp/events`
- `POST /mcp/events`
- `PATCH /mcp/events/{event_id}`
- `DELETE /mcp/events/{event_id}`

**Event Request Body (`EventInput`):**
```json
{
  "summary": "Team Sync",
  "description": "Weekly agenda",
  "start": "2026-12-05T10:00:00+05:30",
  "end": "2026-12-05T11:00:00+05:30"
}
```
*(Both `start` and `end` must include a timezone offset and `end > start`.)*

---

## MCP & Claude Desktop Setup

> **Important:** The MCP server (`mcp_server/server.py`) runs **locally on your machine via `stdio`** inside Claude Desktop and communicates with the FastAPI backend REST API (`https://shared-calendar-application.onrender.com` in production, or `http://127.0.0.1:8000` locally). There is **no remotely hosted MCP server**.

See **[MCP_SETUP.md](MCP_SETUP.md)** for full Claude Desktop configuration, User A / User B setup, and troubleshooting. Quick summary:

1. Install the MCP server dependencies into your Python virtual environment:
   ```bash
   pip install -r mcp_server/requirements.txt
   ```
2. Sign in with **both User A and User B** in the web app at least once so both accounts' OAuth credentials are stored in MongoDB `users`.
3. Configure Claude Desktop (`%APPDATA%\Claude\claude_desktop_config.json` on Windows, or `~/.config/Claude/claude_desktop_config.json` on Linux) using [mcp_server/claude_desktop_config.example.json](file:///home/ayushr/sharedcalendar/mcp_server/claude_desktop_config.example.json):
   - Set `BACKEND_URL`, `MCP_API_TOKEN`, `MCP_USER_A_EMAIL`, and `MCP_USER_B_EMAIL`.
   - On Windows with WSL, use `wsl.exe` with `/usr/bin/env` as shown in the example config.
   - On native Linux, set `"command"` directly to `/path/to/env/bin/python` and `"args"` to `["/path/to/mcp_server/server.py"]`.
4. Attach or load [.agents/skills/calendar-scheduler/SKILL.md](file:///home/ayushr/sharedcalendar/.agents/skills/calendar-scheduler/SKILL.md) in Claude Desktop, then **completely restart Claude Desktop**.

### MCP Tools Exposed
- `list_events(user, start_date?, end_date?)`
- `create_event(user, summary, start, end, description?)`
- `update_event(user, event_id, summary, start, end, description?)`
- `delete_event(user, event_id)`

Every tool requires `user` to be strictly `"A"` or `"B"`; arbitrary emails or invalid values are rejected.

---

## Conflict Detection & Alternative-Slot Workflow

1. When `POST` or `PATCH` is called, `conflict_engine.py` checks if `(new_start < existing_end and new_end > existing_start)` against all timed events (`dateTime`) in the shared calendar.
2. If one or more conflicts are found:
   - `add_conflict_owners` attaches `created_by` from MongoDB `event_metadata` (falling back to Google `creator.email`).
   - `suggestions.py` scans `09:00`–`18:00` in `Asia/Kolkata` in 30-minute increments for up to 2 conflict-free slots matching the requested duration.
   - `log_conflict` writes an audit record to MongoDB `conflict_logs`.
   - The API returns `{"status": "conflict", "message": "...", "conflicts": [...], "alternatives": [...]}`.
3. In the React UI, `EventModal` shows the conflicting events and lets the user click **Use slot** on any alternative to refill and submit.
4. In Claude Desktop, `SKILL.md` instructs Claude to explain who booked the conflicting event, present the backend alternatives, wait for the user's choice, and book the chosen slot.

---

## Testing Both Users

### Web UI
1. Open `http://127.0.0.1:5173` in a normal browser window and sign in as **User A**.
2. Open `http://127.0.0.1:5173` in an Incognito/Private window (or separate browser profile) and sign in as **User B**.
3. Create an event as User A, then attempt to book an overlapping event as User B — verify the conflict warning names User A and offers alternative slots.

### Claude Desktop (Text or Windows Voice Typing `Win + H`)
1. Start a new conversation and ask: *"What meetings are on the calendar tomorrow?"*
2. Claude asks **"Are you User A or User B?"** → Answer `User A`.
3. Schedule, edit, and delete an event as User A.
4. Start another conversation (or ask to switch to User B), book over User A's slot as **User B**, confirm Claude identifies User A's conflicting event and offers alternatives, then confirm one of the alternatives.

---

## Deployment Instructions

### Backend on Render
1. Push the repository to GitHub (verify `.env` files are ignored by `.gitignore`).
2. Create a new **Web Service** on [Render](https://render.com/) connected to your GitHub repo:
   - **Root Directory:** `backend`
   - **Runtime:** Python 3 (ensure Python **3.10+**, e.g. `PYTHON_VERSION=3.12.0`)
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn main:app --host 0.0.0.0 --port $PORT`
   - **Health Check Path:** `/health`
3. Add all variables from `backend/.env.example` in Render's **Environment** tab, with production values:
   - `GOOGLE_REDIRECT_URI=https://<your-render-service>.onrender.com/auth/callback`
   - `FRONTEND_URL=https://<your-vercel-app>.vercel.app`
   - `SESSION_COOKIE_SAMESITE=none`
   - `SESSION_COOKIE_HTTPS_ONLY=true`

### Frontend on Vercel
1. Import the same GitHub repo on [Vercel](https://vercel.com/):
   - **Root Directory:** `frontend`
   - **Framework Preset:** Vite
   - **Build Command:** `npm run build`
   - **Output Directory:** `dist`
2. Add Environment Variable in Vercel:
   - `VITE_API_URL=https://<your-render-service>.onrender.com`
3. `frontend/vercel.json` is already included for SPA routing.

---

## Security Considerations

- **Never commit `.env` files** or `claude_desktop_config.json`; `.gitignore` excludes them.
- **No Google secrets in frontend or MCP server:** Only the FastAPI backend holds `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, and MongoDB user tokens.
- **Constant-time bearer verification:** `/mcp/*` endpoints verify `MCP_API_TOKEN` using `secrets.compare_digest` and fail closed if unconfigured.
- **Strict identity mapping:** The MCP server accepts only `"A"` or `"B"` and resolves emails from `MCP_USER_A_EMAIL` / `MCP_USER_B_EMAIL`; the backend rejects any email not registered in MongoDB `users`.
- **Cross-site HTTPS cookies:** Production deployment requires `SESSION_COOKIE_SAMESITE=none` and `SESSION_COOKIE_HTTPS_ONLY=true` so browsers send session cookies from Vercel (`*.vercel.app`) to Render (`*.onrender.com`).

---

## Pre-Deployment Checklist

- [ ] **MongoDB Atlas connectivity:** Cluster is active, DB user credentials are valid, and Network Access allows Render IPs (`0.0.0.0/0` if dynamic).
- [ ] **Google OAuth redirect URIs:** Both `http://127.0.0.1:8000/auth/callback` (local) and `https://<your-render-service>.onrender.com/auth/callback` (prod) are added in Google Cloud Console, and both User A & User B are listed as Test Users if the app is in Testing mode.
- [ ] **CORS configuration:** `FRONTEND_URL` (and optional `ALLOWED_ORIGINS`) on Render matches your exact Vercel URL (`https://...vercel.app`, no trailing slash).
- [ ] **Backend environment variables:** All keys from `backend/.env.example` are configured on Render, including `SESSION_COOKIE_SAMESITE=none`, `SESSION_COOKIE_HTTPS_ONLY=true`, and `PYTHON_VERSION=3.12.0` (or any Python 3.10+).
- [ ] **Frontend API URL:** `VITE_API_URL` on Vercel points to `https://<your-render-service>.onrender.com` (no trailing slash), then trigger a Vercel redeploy if changed.
- [ ] **MCP backend URL & bearer token:** Update `BACKEND_URL` and `MCP_API_TOKEN` in `claude_desktop_config.json` if pointing Claude Desktop at your deployed Render backend instead of `http://127.0.0.1:8000`.
- [ ] **Test both Google accounts:** Sign in with both User A and User B on the deployed Vercel URL, verify events sync on the shared Google Calendar, and verify cross-user conflict detection & alternative slot booking.
