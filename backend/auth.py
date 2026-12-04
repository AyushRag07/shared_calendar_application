
import os
import secrets
import traceback

from fastapi import APIRouter, Request, HTTPException, Depends
from fastapi.responses import RedirectResponse

from google_auth_oauthlib.flow import Flow
from google.auth.transport.requests import Request as GoogleRequest
from google.oauth2 import id_token

from database import get_database

router = APIRouter(prefix="/auth", tags=["Authentication"])

SCOPES = [
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/userinfo.profile",
    "https://www.googleapis.com/auth/calendar.events",
    "https://www.googleapis.com/auth/calendar.readonly",
]


def create_oauth_flow(state=None, code_verifier=None):
    client_config = {
        "web": {
            "client_id": os.getenv("GOOGLE_CLIENT_ID"),
            "client_secret": os.getenv("GOOGLE_CLIENT_SECRET"),
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [os.getenv("GOOGLE_REDIRECT_URI")]
        }
    }

    flow = Flow.from_client_config(
        client_config,
        scopes=SCOPES,
        state=state,
        code_verifier=code_verifier
    )

    flow.redirect_uri = os.getenv("GOOGLE_REDIRECT_URI")

    return flow


@router.get("/login")
async def login(request: Request):

    # Generate a fresh PKCE verifier for this login attempt
    code_verifier = secrets.token_urlsafe(64)

    flow = create_oauth_flow(code_verifier=code_verifier)

    authorization_url, state = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent"
    )

    # Preserve the original state and verifier for the callback
    request.session["oauth_state"] = state
    request.session["code_verifier"] = code_verifier

    return RedirectResponse(authorization_url)


@router.get("/callback")
async def callback(request: Request, code: str, state: str):

    saved_state = request.session.get("oauth_state")
    code_verifier = request.session.get("code_verifier")

    if not saved_state or state != saved_state:
        raise HTTPException(400, "Invalid OAuth state. Please log in again.")

    if not code_verifier:
        raise HTTPException(400, "Missing PKCE verifier. Please log in again.")

    # Recreate the flow with the SAME verifier used during login
    flow = create_oauth_flow(
        state=saved_state,
        code_verifier=code_verifier
    )

    try:
        flow.fetch_token(code=code)

    except Exception as e:
        print("GOOGLE TOKEN ERROR TYPE:", type(e).__name__)
        print("GOOGLE TOKEN ERROR:", repr(e))
        traceback.print_exc()
        raise HTTPException(
            400,
            "Google authentication failed. Check backend logs."
        )

    credentials = flow.credentials

    try:
        user_info = id_token.verify_oauth2_token(
            credentials.id_token,
            GoogleRequest(),
            os.getenv("GOOGLE_CLIENT_ID"),
            clock_skew_in_seconds=10
        )
    except Exception as e:
        print("GOOGLE ID TOKEN ERROR:", repr(e))
        raise HTTPException(400, "Google ID token verification failed.")

    db = get_database()
    email = user_info["email"]

    await db.users.update_one(
        {"google_id": user_info["sub"]},
        {
            "$set": {
                "google_id": user_info["sub"],
                "email": email,
                "name": user_info.get("name"),
                "credentials": credentials.to_json()
            }
        },
        upsert=True
    )

    request.session.clear()
    request.session["user_email"] = email

    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:5173")
    return RedirectResponse(url=frontend_url)


async def get_current_user(request: Request):

    email = request.session.get("user_email")

    if not email:
        raise HTTPException(401, "Please login first")

    db = get_database()
    user = await db.users.find_one({"email": email})

    if not user:
        raise HTTPException(401, "User not found")

    return user


@router.get("/me")
async def get_me(user=Depends(get_current_user)):
    return {
        "email": user["email"],
        "name": user.get("name"),
    }


@router.post("/logout")
async def logout(request: Request):

    request.session.clear()

    return {"message": "Logged out successfully"}
