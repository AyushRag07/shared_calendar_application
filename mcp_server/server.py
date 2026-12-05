import os
import sys
from datetime import datetime
from typing import Any, Literal
from zoneinfo import ZoneInfo

import httpx
from mcp.server.mcpserver import MCPServer

IST = ZoneInfo("Asia/Kolkata")
USER_ENV_MAP = {
    "A": "MCP_USER_A_EMAIL",
    "B": "MCP_USER_B_EMAIL",
}


mcp = MCPServer(
    name="shared-calendar",
    instructions=(
        "Manage the shared Google Calendar through the FastAPI backend "
        "for User A and User B. Before the first calendar operation, ask "
        "whether the user is User A or User B unless already established. "
        "Always pass the selected user as A or B. Never assume identity. "
        "Always use Asia/Kolkata timezone. Inspect events before editing "
        "or deleting.\n\n"

        "MANDATORY CONFLICT WORKFLOW:\n"
        "When create_event or update_event returns status='conflict', "
        "the event has NOT been created or updated. Do not retry.\n"
        "Read the conflicts array and explain which event conflicts, "
        "its time in IST, and who booked it using created_by.\n"
        "Read the alternatives array and explicitly display EVERY "
        "alternative returned, with readable IST start and end times.\n"
        "Present them as Option 1, Option 2, etc. Ask the user to choose.\n"
        "Do not ask for the event title again if already provided.\n"
        "Do not create or update anything until the user selects an option.\n"
        "If alternatives is empty, explain that no alternatives were returned "
        "and ask for another date or time. Never invent available slots."
    ),
)



def _resolve_user_email(user: str) -> str:
    if user not in USER_ENV_MAP:
        raise ValueError(
            "Invalid user selection. User must be strictly 'A' or 'B'."
        )
    env_var = USER_ENV_MAP[user]
    email = os.getenv(env_var, "").strip()
    if not email:
        raise ValueError(
            f"{env_var} environment variable is not set. "
            "Configure it in Claude Desktop's MCP server env settings."
        )
    return email


def _get_config(user: str) -> tuple[str, dict[str, str]]:
    backend_url = os.getenv("BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")
    token = os.getenv("MCP_API_TOKEN", "").strip()
    if not token:
        raise ValueError(
            "MCP_API_TOKEN environment variable is not set. "
            "Configure it in Claude Desktop's MCP server env settings."
        )

    resolved_email = _resolve_user_email(user)
    headers: dict[str, str] = {
        "Authorization": f"Bearer {token}",
        "X-User-Email": resolved_email,
    }

    return backend_url, headers


def _normalize_ist_iso(dt_str: str) -> str:
    """Parse an ISO-8601 datetime string and normalize it to Asia/Kolkata (+05:30)."""
    parsed = datetime.fromisoformat(dt_str.strip().replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=IST)
    else:
        parsed = parsed.astimezone(IST)
    return parsed.isoformat()


def _format_event_summary(event: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": event.get("id"),
        "summary": event.get("summary") or "(Untitled Event)",
        "description": event.get("description") or "",
        "start": event.get("start"),
        "end": event.get("end"),
        "created_by": event.get("created_by")
        or event.get("creator", {}).get("email")
        or "Unknown",
    }


def _event_date_ist(event: dict[str, Any]) -> str | None:
    start = event.get("start") or {}
    if start.get("dateTime"):
        dt = datetime.fromisoformat(start["dateTime"].replace("Z", "+00:00"))
        return dt.astimezone(IST).date().isoformat()
    if start.get("date"):
        return start["date"]
    return None


async def _backend_request(
    method: str,
    path: str,
    *,
    user: str,
    json_body: dict[str, Any] | None = None,
) -> dict[str, Any]:
    backend_url, headers = _get_config(user)
    url = f"{backend_url}{path}"

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.request(
                method,
                url,
                headers=headers,
                json=json_body,
            )
    except httpx.RequestError as exc:
        print(f"[shared-calendar-mcp] Request error: {exc}", file=sys.stderr)
        raise RuntimeError(
            f"Could not reach FastAPI backend at {backend_url}: {exc}"
        ) from exc

    data: dict[str, Any] = {}
    if response.headers.get("content-type", "").startswith("application/json"):
        data = response.json()

    if response.status_code >= 400:
        detail = data.get("detail") or data.get("message") or response.text
        raise RuntimeError(
            f"Backend returned HTTP {response.status_code}: {detail}"
        )

    return data


@mcp.tool()
async def list_events(
    user: Literal["A", "B"],
    start_date: str | None = None,
    end_date: str | None = None,
) -> dict[str, Any]:
    """
    List events from the shared Google Calendar.

    Args:
        user: Required user selection ('A' or 'B').
        start_date: Optional inclusive start filter in YYYY-MM-DD (Asia/Kolkata).
        end_date: Optional inclusive end filter in YYYY-MM-DD (Asia/Kolkata).
    """
    data = await _backend_request("GET", "/mcp/events", user=user)
    events = data.get("events", [])

    if start_date or end_date:
        filtered = []
        for item in events:
            event_day = _event_date_ist(item)
            if not event_day:
                continue
            if start_date and event_day < start_date:
                continue
            if end_date and event_day > end_date:
                continue
            filtered.append(item)
        events = filtered

    formatted = [_format_event_summary(item) for item in events]
    return {
        "user": user,
        "timezone": "Asia/Kolkata",
        "total_events": len(formatted),
        "events": formatted,
    }


@mcp.tool()
async def create_event(
    user: Literal["A", "B"],
    summary: str,
    start: str,
    end: str,
    description: str = "",
) -> dict[str, Any]:
    """
    Create a new event on the shared Google Calendar with conflict detection.

    Args:
        user: Required user selection ('A' or 'B') attributing event ownership.
        summary: Event title (required).
        start: Start time as ISO-8601 datetime (converted to Asia/Kolkata +05:30).
        end: End time as ISO-8601 datetime (converted to Asia/Kolkata +05:30).
        description: Optional event description or agenda.
    """
    payload = {
        "summary": summary.strip(),
        "description": description.strip(),
        "start": _normalize_ist_iso(start),
        "end": _normalize_ist_iso(end),
    }
    return await _backend_request(
        "POST",
        "/mcp/events",
        user=user,
        json_body=payload,
    )


@mcp.tool()
async def update_event(
    user: Literal["A", "B"],
    event_id: str,
    summary: str,
    start: str,
    end: str,
    description: str = "",
) -> dict[str, Any]:
    """
    Update an existing event on the shared Google Calendar with conflict detection.

    Args:
        user: Required user selection ('A' or 'B') performing the update.
        event_id: Google Calendar event ID (obtain via list_events first).
        summary: Updated event title.
        start: Updated start time as ISO-8601 datetime (Asia/Kolkata +05:30).
        end: Updated end time as ISO-8601 datetime (Asia/Kolkata +05:30).
        description: Updated event description.
    """
    payload = {
        "summary": summary.strip(),
        "description": description.strip(),
        "start": _normalize_ist_iso(start),
        "end": _normalize_ist_iso(end),
    }
    return await _backend_request(
        "PATCH",
        f"/mcp/events/{event_id}",
        user=user,
        json_body=payload,
    )


@mcp.tool()
async def delete_event(
    user: Literal["A", "B"],
    event_id: str,
) -> dict[str, Any]:
    """
    Delete an existing event from the shared Google Calendar.

    Args:
        user: Required user selection ('A' or 'B') performing the deletion.
        event_id: Google Calendar event ID (confirm with user via list_events first).
    """
    return await _backend_request(
        "DELETE",
        f"/mcp/events/{event_id}",
        user=user,
    )


if __name__ == "__main__":
    mcp.run(transport="stdio")
