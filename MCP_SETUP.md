# MCP Server & Claude Desktop Setup Guide

This guide explains how to connect **Claude Desktop** to your Shared Google Calendar using the local Python MCP server.

> **Important Architecture Note:** The MCP server (`mcp_server/server.py`) runs **locally on your machine over `stdio`** and communicates with the FastAPI backend REST API (`https://shared-calendar-application.onrender.com` in production, or `http://127.0.0.1:8000` locally). There is **no remotely hosted MCP server**.

---

## How It Works

1. Claude Desktop spawns `mcp_server/server.py` as a local subprocess using `stdio` (JSON-RPC over stdin/stdout).
2. The MCP server exposes four tools:
   - `list_events(user, start_date?, end_date?)`
   - `create_event(user, summary, start, end, description?)`
   - `update_event(user, event_id, summary, start, end, description?)`
   - `delete_event(user, event_id)`
3. Every tool requires `user` to be strictly `"A"` or `"B"`. The MCP server maps `"A"` → `MCP_USER_A_EMAIL` and `"B"` → `MCP_USER_B_EMAIL` internally, and rejects missing values, invalid options, or arbitrary email addresses.
4. The MCP server sends requests to FastAPI's `/mcp/events*` endpoints with:
   - `Authorization: Bearer <MCP_API_TOKEN>`
   - `X-User-Email: <mapped Google account email>`
5. The FastAPI backend verifies `MCP_API_TOKEN` using constant-time comparison (`secrets.compare_digest`), loads that user's saved Google OAuth credentials from MongoDB `users`, and reuses the shared Google Calendar, conflict detection, and alternative slot logic.

---

## Prerequisites

1. Python **3.10+** with the MCP dependencies installed:
   ```bash
   pip install -r mcp_server/requirements.txt
   ```
2. Both **User A** and **User B** Google accounts must have signed in at least once through the web frontend so their OAuth tokens exist in MongoDB `users`.
3. You have the `MCP_API_TOKEN` value configured on your FastAPI backend (`backend/.env` locally or Render Environment Variables in production).

---

## Claude Desktop Configuration

Open your Claude Desktop configuration file:
- **Windows:** `%APPDATA%\Claude\claude_desktop_config.json`
- **macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`
- **Linux:** `~/.config/Claude/claude_desktop_config.json`

Replace all placeholder values (`<...>`) with your own settings. **Never commit `claude_desktop_config.json` or real tokens.**

### Option 1: Connecting to the Deployed Render Backend (Recommended for Demo)

#### Windows (with WSL Python environment)
```json
{
  "mcpServers": {
    "shared-calendar": {
      "command": "wsl.exe",
      "args": [
        "-e",
        "/usr/bin/env",
        "BACKEND_URL=https://shared-calendar-application.onrender.com",
        "MCP_API_TOKEN=<YOUR_MCP_API_TOKEN>",
        "MCP_USER_A_EMAIL=<USER_A_GOOGLE_EMAIL>",
        "MCP_USER_B_EMAIL=<USER_B_GOOGLE_EMAIL>",
        "/home/<your-wsl-user>/sharedcalendar/env/bin/python",
        "/home/<your-wsl-user>/sharedcalendar/mcp_server/server.py"
      ]
    }
  }
}
```

#### macOS / Native Linux (or Native Windows Python)
```json
{
  "mcpServers": {
    "shared-calendar": {
      "command": "/path/to/sharedcalendar/env/bin/python",
      "args": ["/path/to/sharedcalendar/mcp_server/server.py"],
      "env": {
        "BACKEND_URL": "https://shared-calendar-application.onrender.com",
        "MCP_API_TOKEN": "<YOUR_MCP_API_TOKEN>",
        "MCP_USER_A_EMAIL": "<USER_A_GOOGLE_EMAIL>",
        "MCP_USER_B_EMAIL": "<USER_B_GOOGLE_EMAIL>"
      }
    }
  }
}
```

### Option 2: Connecting to Local FastAPI Backend
Use the exact same config above, but set:
```text
BACKEND_URL=http://127.0.0.1:8000
```
and ensure `uvicorn main:app --reload --host 127.0.0.1 --port 8000` is running from `backend/`.

---

## Skill Instructions (`SKILL.md`)

Load or attach [.agents/skills/calendar-scheduler/SKILL.md](.agents/skills/calendar-scheduler/SKILL.md) in Claude Desktop (for example, as a Project Knowledge file / custom instructions or Skill) so Claude consistently:
1. Asks **"Are you User A or User B?"** before the first calendar action in a conversation.
2. Remembers the selected identity (`"A"` or `"B"`) throughout the conversation and confirms any switch.
3. Converts natural-language or voice-dictated times (`Win + H` on Windows) into `Asia/Kolkata` (`+05:30`).
4. Searches with `list_events` before updating or deleting, and confirms event identity before calling `delete_event`.
5. Explains conflicts including who booked the existing event (`created_by`), presents the backend's `alternatives`, waits for the user's choice, and books the chosen slot.

After saving `claude_desktop_config.json`, **fully quit and restart Claude Desktop** (including from the system tray on Windows) so it reloads the MCP server.

---

## Troubleshooting

| Symptom | Cause | Fix |
| :--- | :--- | :--- |
| Tools do not appear in Claude Desktop | Config path, Python path, or `claude_desktop_config.json` JSON syntax error, or Claude not restarted | Validate JSON syntax, verify paths to `python` and `mcp_server/server.py`, and fully quit + reopen Claude Desktop. |
| `MCP_API_TOKEN environment variable is not set` | Env vars not passed to `server.py` (common with `wsl.exe` if `env` block isn't forwarded) | Use `/usr/bin/env KEY=VALUE ...` inside `"args"` for `wsl.exe` as shown above, or `"env"` for native Python. |
| `Backend returned HTTP 401: Invalid MCP bearer token` | `MCP_API_TOKEN` in Claude config doesn't match the backend's `MCP_API_TOKEN` | Ensure both `claude_desktop_config.json` and Render/`backend/.env` have the exact same token. |
| `Backend returned HTTP 404: User '...' not found` | That Google account hasn't logged in via Google OAuth yet | Sign in once with both User A and User B on https://shared-calendar-application.vercel.app/. |
| Timeout on first Render request | Render free instance waking from sleep | Wait 30–60 seconds or hit `/health` first, then retry the prompt. |
| `stdio` JSON parse error in Claude logs | Extra output written to `stdout` | Keep all debug prints on `sys.stderr` (never `print()` to `stdout` in `server.py`). |
