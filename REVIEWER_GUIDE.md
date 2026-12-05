# Reviewer Guide — Shared Google Calendar Application

This guide explains how reviewers can inspect and test the live **Shared Google Calendar** application across two Google accounts without needing local source setup.

---

## Live Application Links

| Resource | URL |
| :--- | :--- |
| **Live Frontend (Vercel)** | https://shared-calendar-application.vercel.app/ |
| **Live Backend API (Render)** | https://shared-calendar-application.onrender.com |
| **Swagger API Docs (OpenAPI)** | https://shared-calendar-application.onrender.com/docs |
| **Backend Health Check** | https://shared-calendar-application.onrender.com/health |

> **Cold-Start Note:** Because the backend is hosted on Render, the very first request after an idle period may take 30–60 seconds to wake up. You can open `/health` first to confirm it returns `{"status":"healthy"}`.

---

## Before You Sign In (Google OAuth Test Users)

- This application uses **Google OAuth 2.0 (PKCE)** to read and write events on a single shared Google Calendar (`SHARED_CALENDAR_ID`).
- If the Google Cloud OAuth consent screen is in **Testing** mode, only Google accounts explicitly listed under **Test users** (and granted access to the shared Google Calendar) can sign in.
- **Never share Gmail passwords.** Multi-user behavior across the two authorized accounts (User A and User B) is demonstrated in the project walkthrough, or can be tested directly if your reviewer Gmail accounts have been added as OAuth Test Users and shared on the calendar.

---

## Step-by-Step Testing Walkthrough

### 1. Inspect Public Backend & API Docs
1. Open https://shared-calendar-application.onrender.com/health → verify `{"status":"healthy"}`.
2. Open https://shared-calendar-application.onrender.com/docs → inspect the FastAPI Swagger UI showing:
   - Auth endpoints (`/auth/login`, `/auth/callback`, `/auth/me`, `/auth/logout`)
   - Browser event endpoints (`/events`, `/events/{event_id}`)
   - Bearer-protected MCP endpoints (`/mcp/events`, `/mcp/events/{event_id}`)

### 2. Sign In as User A & User B
1. **User A (Normal Browser Window):**
   - Open https://shared-calendar-application.vercel.app/.
   - Click **Sign in with Google** and authenticate with Account A.
   - Confirm you are redirected back to the calendar dashboard and see User A's email/name in the header.
2. **User B (Incognito / Private Window):**
   - Open https://shared-calendar-application.vercel.app/ in a separate Incognito/Private browser window (so cookies stay isolated).
   - Sign in with Account B.
   - Confirm both users see the exact same events from the shared Google Calendar, with ownership badges distinguishing your events from collaborator events.

### 3. Test Event Creation, Editing, and Deletion
1. **Create:** Click **New Event** (or click any day on the monthly grid), enter a title, date, start time, and end time, and click **Create Event**.
   - Refresh the page (and check User B's window via **Refresh**) to verify the event persists in Google Calendar and displays the creator's identity.
2. **Edit:** Click an existing event chip or sidebar item, change its time or description, and click **Save Changes**.
3. **Delete:** Open an event, click **Delete**, then **Confirm** to remove it from the shared calendar.

### 4. Test Real-Time Conflict Detection & Alternative Slots
1. In **User A's** window, create an event (for example, tomorrow `10:00 AM – 11:00 AM`).
2. In **User B's** window, attempt to create an overlapping event (for example, tomorrow `10:30 AM – 11:30 AM`).
3. Verify the modal displays:
   - A **Scheduling Conflict Detected** warning listing User A's conflicting event and who booked it (`created_by`).
   - Up to two conflict-free **alternative slots** (within 9:00 AM – 6:00 PM `Asia/Kolkata`) returned by the backend.
4. Click **Use slot** on one of the suggested alternatives, then click **Create Event** to confirm the conflict-free booking succeeds and appears for both users.
5. *(Optional)* Verify back-to-back booking: create an event starting at `11:00 AM – 12:00 PM` immediately after `10:00 AM – 11:00 AM` and confirm no conflict is raised.

---

## Testing Claude Desktop + Local MCP Integration

The MCP server runs **locally via `stdio`** (it is not a remote MCP server) and connects to the FastAPI REST API using a bearer token (`MCP_API_TOKEN`). See [MCP_SETUP.md](MCP_SETUP.md) for full configuration and voice/text test instructions.
