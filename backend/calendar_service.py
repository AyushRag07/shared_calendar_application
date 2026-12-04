
import os

from dotenv import load_dotenv
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

load_dotenv()

SCOPES = [
    "https://www.googleapis.com/auth/calendar.events",
    "https://www.googleapis.com/auth/calendar.readonly",
]


def get_calendar_service(credentials_info):
    """
    Build Google Calendar service using a user's OAuth credentials.
    """

    credentials = Credentials.from_authorized_user_info(
        credentials_info,
        scopes=SCOPES
    )

    if credentials.expired and credentials.refresh_token:
        credentials.refresh(Request())

    service = build(
        "calendar",
        "v3",
        credentials=credentials,
        cache_discovery=False
    )

    return service, credentials


def get_events(credentials_info):
    service, credentials = get_calendar_service(credentials_info)

    calendar_id = os.getenv("SHARED_CALENDAR_ID")

    events = []
    page_token = None

    while True:
        response = service.events().list(
            calendarId=calendar_id,
            singleEvents=True,
            orderBy="startTime",
            pageToken=page_token
        ).execute()

        events.extend(response.get("items", []))
        page_token = response.get("nextPageToken")

        if not page_token:
            break

    return events, credentials


def create_event(credentials_info, event_data):
    service, credentials = get_calendar_service(credentials_info)

    calendar_id = os.getenv("SHARED_CALENDAR_ID")

    event = service.events().insert(
        calendarId=calendar_id,
        body=event_data
    ).execute()

    return event, credentials


def update_event(credentials_info, event_id, event_data):
    service, credentials = get_calendar_service(credentials_info)

    calendar_id = os.getenv("SHARED_CALENDAR_ID")

    event = service.events().patch(
        calendarId=calendar_id,
        eventId=event_id,
        body=event_data
    ).execute()

    return event, credentials


def delete_event(credentials_info, event_id):
    service, credentials = get_calendar_service(credentials_info)

    calendar_id = os.getenv("SHARED_CALENDAR_ID")

    service.events().delete(
        calendarId=calendar_id,
        eventId=event_id
    ).execute()

    return {"message": "Event deleted successfully"}, credentials
