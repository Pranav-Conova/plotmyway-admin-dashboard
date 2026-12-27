"""Google sign-in, for the people in ADMIN_EMAILS only."""

from functools import lru_cache

from authlib.integrations.starlette_client import OAuth, OAuthError
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

from app.config import get_settings

router = APIRouter(prefix="/api/auth")


@lru_cache
def _google():
    s, oauth = get_settings(), OAuth()
    if not s.google_oauth_client_id:
        return None
    return oauth.register(
        "google",
        client_id=s.google_oauth_client_id,
        client_secret=s.google_oauth_client_secret,
        server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
        client_kwargs={"scope": "openid email profile", "code_challenge_method": "S256"},
    )


async def require_admin(request: Request) -> str:
    """The admin's email. Checked against ADMIN_EMAILS each time, so removing someone works at
    once, not when their cookie expires."""
    email = request.session.get("email")
    if not email or email not in get_settings().admins:
        request.session.clear()
        raise HTTPException(401, "Sign in to continue.")
    return email


@router.get("/google/start")
async def google_start(request: Request):
    google = _google()
    if not google:
        raise HTTPException(404, "Google sign-in isn't configured.")
    return await google.authorize_redirect(
        request, f"{get_settings().public_origin}/api/auth/google/callback"
    )


@router.get("/google/callback")
async def google_callback(request: Request):
    google = _google()
    if not google:
        raise HTTPException(404, "Google sign-in isn't configured.")
    try:
        token = await google.authorize_access_token(request)
    except OAuthError:
        return RedirectResponse("/login?error=failed")
    info = token.get("userinfo") or {}
    email = str(info.get("email", "")).lower()
    request.session.clear()
    if not info.get("email_verified") or email not in get_settings().admins:
        return RedirectResponse("/login?error=not_allowed")
    request.session["email"] = email
    return RedirectResponse("/")


@router.get("/me")
async def me(email: str = Depends(require_admin)) -> dict[str, str]:
    return {"email": email}


@router.post("/logout", status_code=204)
async def logout(request: Request) -> None:
    request.session.clear()


class DevLogin(BaseModel):
    email: str


@router.post("/dev-login", status_code=204)
async def dev_login(body: DevLogin, request: Request) -> None:
    """Local development only: signs in without Google."""
    if not get_settings().is_local:
        raise HTTPException(404, "Not found")
    if body.email.lower() not in get_settings().admins:
        raise HTTPException(403, "That email isn't an admin.")
    request.session["email"] = body.email.lower()
