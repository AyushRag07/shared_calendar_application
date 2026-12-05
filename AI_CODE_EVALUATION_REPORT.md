# AI Code Evaluation & Testing Report

## 1. AI Assistant Used & Prompting Approach

- **AI Assistant:** Antigravity (powered by Gemini), used alongside the developer's existing FastAPI, MongoDB Atlas, and Google Calendar backend (`auth.py`, `calendar_service.py`, `conflict_engine.py`, `database.py`, `suggestions.py`, and initial `main.py`).
- **How AI Was Prompted & Guided:**
  1. **Inspect-first workflow:** Before writing frontend or MCP code, the assistant inspected all existing backend modules and `.env` variable keys to verify exact request/response schemas and prevent invented endpoints.
  2. **Stage-by-stage implementation:** Work was split into small stages (backend integration prep → React + Vite scaffold → Google OAuth session flow → calendar display → CRUD + conflict/alternative-slot modal → MCP server + `SKILL.md` → automated tests & deployment docs), with build/test checks after each stage.
  3. **Targeted debugging without guessing:** When issues occurred (such as post-OAuth session persistence or MCP SDK API differences), the assistant ran HTTP/header and module checks first to isolate the exact root cause before editing any file.
  4. **Minimal-change constraint:** Backend core scheduling, conflict detection, and suggestion algorithms were reused rather than rewritten or duplicated.

---

## 2. Actual Bugs & Edge Cases Encountered and Fixed

| # | Issue / Edge Case Observed | Root Cause | How It Was Fixed |
| :--- | :--- | :--- | :--- |
| 1 | **Post-OAuth redirect showed the login screen again (`GET /auth/me` returned `401`)** | Backend `GOOGLE_REDIRECT_URI` and frontend `VITE_API_URL` used `127.0.0.1:8000`, while `FRONTEND_URL` and Vite served on `localhost:5173`. Browsers treat `localhost` and `127.0.0.1` as cross-site, so `SameSite=Lax` session cookies set on `127.0.0.1` were withheld on `fetch()` requests from `localhost`. | Standardized local dev on `127.0.0.1` (`FRONTEND_URL=http://127.0.0.1:5173`, `host: "127.0.0.1"` in `frontend/vite.config.js`, and `127.0.0.1:8000` in `frontend/.env`). Also made `SESSION_COOKIE_SAMESITE` and `SESSION_COOKIE_HTTPS_ONLY` env-configurable so production (`Vercel` ↔ `Render`) can use `none` + `true` over HTTPS. |
| 2 | **OAuth callback returned raw JSON & frontend lacked a session check endpoint** | `GET /auth/callback` originally returned `{"message": "Login successful", "email": ...}` on port `8000`, leaving browser users on a JSON screen, and there was no `/auth/me` route to check active sessions on load. | Updated `/auth/callback` in `backend/auth.py` to return `RedirectResponse(url=frontend_url)` and added `GET /auth/me` returning `{"email", "name"}`. |
| 3 | **Event ownership (`created_by`) missing on `GET /events`** | `POST /events` stored `created_by` in MongoDB `event_metadata` and `add_conflict_owners` attached it on conflicts, but `GET /events` returned raw Google Calendar events without `created_by`. | Reused `add_conflict_owners(events)` inside `perform_list_events` in `backend/main.py` so the React UI and MCP `list_events` show accurate event owners. |
| 4 | **`mcp` SDK v2 breaking import change (`ModuleNotFoundError: mcp.server.fastmcp`)** | Installing `mcp` (`2.3.0`) removed `mcp.server.fastmcp.FastMCP` in favor of `mcp.server.mcpserver.MCPServer` (along with `Tool.input_schema` and `CallToolResult.is_error`). | Inspected `mcp 2.3.0` module exports directly and implemented `mcp_server/server.py` using `MCPServer` over `stdio`. |
| 5 | **Multi-user MCP identity & strict validation (`User A` vs `User B`)** | A single Claude Desktop installation needed to operate on behalf of two distinct Google accounts without trusting arbitrary email inputs from LLM prompts. | Replaced free-form `user_email` inputs in `mcp_server/server.py` with required `user: Literal["A", "B"]`, mapping strictly to `MCP_USER_A_EMAIL` / `MCP_USER_B_EMAIL` and forwarding via `X-User-Email` + bearer auth (`MCP_API_TOKEN`). Updated `.agents/skills/calendar-scheduler/SKILL.md` so Claude asks *"Are you User A or User B?"* before the first operation. |
| 6 | **Missing Render deployment manifest (`backend/requirements.txt`) & Python version requirement** | `backend/` had no `requirements.txt` for Render builds, and `backend/main.py` uses Python 3.10+ union syntax (`str | None`) while `suggestions.py` uses `zoneinfo`. | Created `backend/requirements.txt` (including `dnspython` for `mongodb+srv://` and `itsdangerous` for `SessionMiddleware`) and documented Python 3.10+ in `README.md`. |
| 7 | **Time-boundary & timezone validation edge cases** | Naive ISO datetimes without timezone offsets would break timezone-aware conflict comparisons; adjacent back-to-back events must not be treated as overlaps; `PATCH` updates must not conflict against the event being edited; all-day Google events omit `dateTime`. | Verified `validate_event_times` rejects naive datetimes and `start >= end` (`400`), `find_conflicts` normalizes `"Z"` / offsets and skips all-day events, `has_conflict` uses strict `<` / `>`, `perform_update_event` excludes `event_id`, and `frontend/src/utils/dateUtils.js` (`buildTimezoneIso`) always attaches the local timezone offset. |

---

## 3. Automated Testing Approach & Actual Results

### Automated vs. Manual Testing Scope
- **Automated tests (`backend/tests/`):** Use Python's built-in **`unittest`** framework and FastAPI `TestClient`. Database collections (`users`, `event_metadata`, `conflict_logs`) and Google Calendar API calls (`get_events`, `create_event`, `update_event`, `delete_event`) are mocked in-memory so tests run deterministically offline without modifying real calendars.
- **MCP `stdio` & Frontend Build Checks:** Executed locally against `mcp_server/server.py` over real `stdio` and `vite build` in `frontend/`.
- **Live URL Availability Checks:** Verified HTTP `200` responses from the deployed Vercel and Render endpoints via `curl`.
- **Manual Production End-to-End Tests (OAuth login for both Google accounts, live Google Calendar sync, and live Claude Desktop voice dictation against Render):** Must be performed interactively by the user/reviewer (marked as **Pending manual verification** below).

### Observed Automated Execution Results

#### A. Backend Unit & Integration Suite (`python -m unittest discover -s tests -v` in `backend/`)
- **Result:** **9 passed, 0 failed** (`Ran 9 tests in 0.128s — OK`)

| Test File | Test Case | Status | What It Verifies |
| :--- | :--- | :--- | :--- |
| `backend/tests/test_conflict_engine.py` | `test_partial_and_full_overlaps` | Passed | Partial start/end overlaps, contained events, enclosing events |
| `backend/tests/test_conflict_engine.py` | `test_non_overlapping_events` | Passed | Earlier/later same-day slots and different-day slots return `[]` |
| `backend/tests/test_conflict_engine.py` | `test_back_to_back_events_do_not_conflict` | Passed | Adjacent boundaries (`09:00–10:00`, `10:00–11:00`, `11:00–12:00`) do not conflict |
| `backend/tests/test_conflict_engine.py` | `test_mixed_timezones_utc_vs_ist` | Passed | Overlapping and adjacent slots across UTC (`Z`) and `Asia/Kolkata` (`+05:30`) |
| `backend/tests/test_conflict_engine.py` | `test_all_day_events_without_datetime_are_skipped` | Passed | All-day `start.date` events do not crash or trigger false overlaps |
| `backend/tests/test_suggestions.py` | `test_suggests_max_two_free_ist_slots_excluding_requested` | Passed | Suggests up to 2 free 30-min-step slots in `Asia/Kolkata`, skipping original slot |
| `backend/tests/test_suggestions.py` | `test_converts_utc_request_to_ist_working_hours` | Passed | Converts UTC request to `09:00–18:00` IST working hours and ensures conflict-free slots |
| `backend/tests/test_suggestions.py` | `test_returns_empty_when_working_day_is_fully_booked` | Passed | Returns `[]` when the entire `09:00–18:00` IST workday is occupied |
| `backend/tests/test_events_integration.py` | `test_cross_user_conflict_back_to_back_update_and_mcp_security` | Passed | `401` on missing/bad bearer token, `404` on unknown email, `400` on naive/inverted times, User A create, User B cross-user UTC overlap returning `created_by=User A` + alternatives + `conflict_logs` entry, User B back-to-back create, `PATCH` self-update vs. colliding update, shared `GET` list ownership, and `DELETE` |

#### B. MCP Server (`stdio`) & Frontend Build Checks
- **MCP `stdio` Handshake & Schema Validation:** Passed — `mcp_server/server.py` initialized over `stdio`, registered `['list_events', 'create_event', 'update_event', 'delete_event']`, and rejected invalid `user: "C"` (`is_error = True`).
- **Frontend Production Build (`npm --prefix frontend run build`):** Passed — `1598 modules transformed`, built `dist/` in `1.84s` with 0 errors.

#### C. Live Deployment URL Checks (`curl`)
- `https://shared-calendar-application.vercel.app` → **HTTP 200**
- `https://shared-calendar-application.onrender.com/health` → **HTTP 200** (`{"status":"healthy"}`)
- `https://shared-calendar-application.onrender.com/docs` → **HTTP 200**

#### D. Manual / Live Production Tests (Pending User/Reviewer Execution)
- [ ] **Pending:** Interactive Google OAuth sign-in for both User A and User B on `https://shared-calendar-application.vercel.app/` (requires browser + Google test-user accounts).
- [ ] **Pending:** Live Claude Desktop text + `Win + H` voice dictation walkthrough against the deployed Render backend (`BACKEND_URL=https://shared-calendar-application.onrender.com`).
