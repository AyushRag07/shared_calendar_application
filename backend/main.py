
import json
import os
import secrets
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import APIRouter, FastAPI, Depends, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from starlette.middleware.sessions import SessionMiddleware
from starlette.concurrency import run_in_threadpool
from googleapiclient.errors import HttpError

from database import connect_db, close_db, get_database
from auth import router as auth_router, get_current_user

from calendar_service import (
    get_events,
    create_event,
    update_event,
    delete_event,
)

from conflict_engine import find_conflicts
from suggestions import find_alternative_slots


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_db()
    yield
    await close_db()


app = FastAPI(
    title="Shared Calendar API",
    description="Multi-user Google Calendar with conflict detection",
    version="1.0.0",
    lifespan=lifespan,
)


FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")
ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("ALLOWED_ORIGINS", FRONTEND_URL).split(",")
    if origin.strip()
]
SESSION_COOKIE_SAMESITE = os.getenv("SESSION_COOKIE_SAMESITE", "lax")
SESSION_COOKIE_HTTPS_ONLY = (
    os.getenv("SESSION_COOKIE_HTTPS_ONLY", "false").lower() == "true"
)

app.add_middleware(
    SessionMiddleware,
    secret_key=os.getenv("SESSION_SECRET"),
    same_site=SESSION_COOKIE_SAMESITE,
    https_only=SESSION_COOKIE_HTTPS_ONLY,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)


# Request body for creating/updating events
class EventInput(BaseModel):
    summary: str = Field(min_length=1)
    description: str = ""
    start: datetime
    end: datetime


def validate_event_times(start, end):
    if start.tzinfo is None or end.tzinfo is None:
        raise HTTPException(
            status_code=400,
            detail="Start and end must include timezone information."
        )

    if start >= end:
        raise HTTPException(
            status_code=400,
            detail="Event end must be after event start."
        )


async def get_user_credentials(user):
    credentials = user.get("credentials")

    if not credentials:
        raise HTTPException(401, "Google Calendar credentials not found.")

    if isinstance(credentials, str):
        credentials = json.loads(credentials)

    return credentials


async def save_updated_credentials(user, credentials):
    db = get_database()

    await db.users.update_one(
        {"google_id": user["google_id"]},
        {"$set": {"credentials": credentials.to_json()}}
    )

async def log_conflict(user, event, conflicts, alternatives, action="create"):
    db = get_database()

    conflict_data = {
        "user_email": user["email"],
        "action": action,
        "requested_event": {
            "summary": event.summary,
            "start": event.start.isoformat(),
            "end": event.end.isoformat()
        },
        "conflicting_events": [
            {
                "event_id": item.get("id"),
                "summary": item.get("summary"),
                "start": item.get("start"),
                "end": item.get("end")
            }
            for item in conflicts
        ],
        "alternatives": alternatives,
        "created_at": datetime.now(timezone.utc).isoformat()
    }

    await db.conflict_logs.insert_one(conflict_data)


def event_to_google_format(event):
    return {
        "summary": event.summary,
        "description": event.description,
        "start": {
            "dateTime": event.start.isoformat(),
        },
        "end": {
            "dateTime": event.end.isoformat(),
        },
    }


@app.get("/")
async def home():
    return {"message": "Shared Calendar API is running"}


@app.get("/health")
async def health():
    return {"status": "healthy"}

@app.get("/calendar/test")
async def test_calendar(user=Depends(get_current_user)):

    credentials_info = await get_user_credentials(user)

    try:
        events, credentials = await run_in_threadpool(
            get_events,
            credentials_info
        )

        await save_updated_credentials(user, credentials)

        return {
            "status": "success",
            "calendar_id": os.getenv("SHARED_CALENDAR_ID"),
            "total_events": len(events),
            "events": events
        }

    except HttpError as error:
        raise HTTPException(
            502,
            f"Google Calendar error: {error}"
        )


# GET: Retrieve all shared calendar events
async def perform_list_events(user):
    credentials_info = await get_user_credentials(user)

    try:
        events, credentials = await run_in_threadpool(
            get_events, credentials_info
        )

        await save_updated_credentials(user, credentials)
        events = await add_conflict_owners(events)

        return {"events": events}

    except HttpError as error:
        raise HTTPException(502, f"Google Calendar error: {error}")


# POST: Create an event after checking conflicts
async def perform_create_event(event: EventInput, user):
    validate_event_times(event.start, event.end)

    credentials_info = await get_user_credentials(user)

    try:
        existing_events, credentials = await run_in_threadpool(
            get_events, credentials_info
        )

        conflicts = find_conflicts(
            event.start,
            event.end,
            existing_events
        )

        if conflicts:
            conflicts = await add_conflict_owners(conflicts)

            alternatives = find_alternative_slots(
                event.start,
                event.end,
                existing_events,
                timezone="Asia/Kolkata",
                max_suggestions=2
            )

            await log_conflict(
                user,
                event,
                conflicts,
                alternatives,
                action="create"
            )

            return {
                "status": "conflict",
                "message": "This time slot is already occupied.",
                "conflicts": conflicts,
                "alternatives": alternatives
            }

        google_event = event_to_google_format(event)

        created_event, credentials = await run_in_threadpool(
            create_event,
            credentials_info,
            google_event
        )

        await save_updated_credentials(user, credentials)

        await save_event_metadata(created_event, user, is_new=True)

        return {
            "status": "success",
            "message": "Event created successfully.",
            "event": created_event
        }

    except HttpError as error:
        raise HTTPException(502, f"Google Calendar error: {error}")


@app.get("/events")
async def list_events(user=Depends(get_current_user)):
    return await perform_list_events(user)


@app.post("/events")
async def add_event(
    event: EventInput,
    user=Depends(get_current_user)
):
    return await perform_create_event(event, user)

async def save_event_metadata(event, user, is_new=True):
    db = get_database()

    now = datetime.now(timezone.utc).isoformat()

    if is_new:
        metadata = {
            "event_id": event["id"],
            "created_by": user["email"],
            "created_at": now,
            "updated_at": now
        }

        await db.event_metadata.insert_one(metadata)

    else:
        await db.event_metadata.update_one(
            {"event_id": event["id"]},
            {
                "$set": {
                    "updated_at": now
                }
            }
        )

async def add_conflict_owners(conflicts):
    db = get_database()

    for event in conflicts:
        metadata = await db.event_metadata.find_one(
            {"event_id": event["id"]}
        )

        event["created_by"] = (
            metadata["created_by"]
            if metadata
            else event.get("creator", {}).get("email")
        )

    return conflicts


# PATCH: Update an existing event
async def perform_update_event(event_id: str, event: EventInput, user):
    validate_event_times(event.start, event.end)

    credentials_info = await get_user_credentials(user)

    try:
        existing_events, credentials = await run_in_threadpool(
            get_events, credentials_info
        )

        # Do not compare the event against itself
        other_events = [
            item for item in existing_events
            if item.get("id") != event_id
        ]

        conflicts = find_conflicts(
            event.start,
            event.end,
            other_events
        )

        if conflicts:
            conflicts = await add_conflict_owners(conflicts)
            alternatives = find_alternative_slots(
                event.start,
                event.end,
                other_events,
                timezone="Asia/Kolkata",
                max_suggestions=2
            )

            await log_conflict(
                user,
                event,
                conflicts,
                alternatives,
                action="update"
            )

            return {
                "status": "conflict",
                "message": "The updated time conflicts with another event.",
                "conflicts": conflicts,
                "alternatives": alternatives
            }

        google_event = event_to_google_format(event)

        updated_event, credentials = await run_in_threadpool(
            update_event,
            credentials_info,
            event_id,
            google_event
        )

        await save_updated_credentials(user, credentials)
        await save_event_metadata(updated_event, user, is_new=False)

        return {
            "status": "success",
            "message": "Event updated successfully.",
            "event": updated_event
        }

    except HttpError as error:
        raise HTTPException(502, f"Google Calendar error: {error}")


# DELETE: Delete an event
async def perform_delete_event(event_id: str, user):
    credentials_info = await get_user_credentials(user)

    try:
        result, credentials = await run_in_threadpool(
            delete_event,
            credentials_info,
            event_id
        )

        await save_updated_credentials(user, credentials)

        return result

    except HttpError as error:
        raise HTTPException(502, f"Google Calendar error: {error}")


@app.patch("/events/{event_id}")
async def edit_event(
    event_id: str,
    event: EventInput,
    user=Depends(get_current_user)
):
    return await perform_update_event(event_id, event, user)


@app.delete("/events/{event_id}")
async def remove_event(
    event_id: str,
    user=Depends(get_current_user)
):
    return await perform_delete_event(event_id, user)


# --- Protected MCP Endpoints (Bearer Token Auth) ---

async def get_mcp_user(
    authorization: str | None = Header(default=None),
    x_user_email: str | None = Header(default=None, alias="X-User-Email"),
    user_email: str | None = Query(default=None),
):
    expected_token = os.getenv("MCP_API_TOKEN")
    if not expected_token:
        raise HTTPException(
            status_code=500,
            detail="MCP_API_TOKEN is not configured on the server."
        )

    if not authorization:
        raise HTTPException(
            status_code=401,
            detail="Missing Authorization Bearer token."
        )

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token or not secrets.compare_digest(
        token.strip(), expected_token
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid MCP bearer token."
        )

    target_email = (
        user_email
        or x_user_email
        or os.getenv("MCP_DEFAULT_USER_EMAIL")
    )
    if not target_email:
        raise HTTPException(
            status_code=400,
            detail=(
                "Google account email is required. Provide X-User-Email "
                "header, user_email query parameter, or MCP_DEFAULT_USER_EMAIL."
            ),
        )

    db = get_database()
    user = await db.users.find_one({"email": target_email.strip()})
    if not user:
        raise HTTPException(
            status_code=404,
            detail=(
                f"User '{target_email.strip()}' not found. "
                "Please sign in with this Google account in the web app first."
            ),
        )

    return user


mcp_router = APIRouter(prefix="/mcp", tags=["MCP"])


@mcp_router.get("/events")
async def mcp_list_events(user=Depends(get_mcp_user)):
    return await perform_list_events(user)


@mcp_router.post("/events")
async def mcp_create_event(
    event: EventInput,
    user=Depends(get_mcp_user),
):
    return await perform_create_event(event, user)


@mcp_router.patch("/events/{event_id}")
async def mcp_update_event(
    event_id: str,
    event: EventInput,
    user=Depends(get_mcp_user),
):
    return await perform_update_event(event_id, event, user)


@mcp_router.delete("/events/{event_id}")
async def mcp_delete_event(
    event_id: str,
    user=Depends(get_mcp_user),
):
    return await perform_delete_event(event_id, user)


app.include_router(mcp_router)
