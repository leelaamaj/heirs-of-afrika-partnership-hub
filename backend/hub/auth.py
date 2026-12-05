import hashlib
import hmac
import os
import secrets
from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from .db import get_db
from .models import Staff, StaffSession, utc_now
from .schemas import Login

COOKIE_NAME = "hub_session"
SESSION_DURATION = timedelta(hours=8)
router = APIRouter(prefix="/api/auth")
Db = Annotated[Session, Depends(get_db)]


def password_hash(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1)
    return f"{salt}:{digest.hex()}"


DUMMY_HASH = password_hash(secrets.token_urlsafe(32))


def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def same_site_mutation(request: Request):
    # A cross-origin browser cannot add this header without a successful CORS preflight.
    if request.method not in {"GET", "HEAD", "OPTIONS"} and request.headers.get("X-Hub-Request") != "1":
        raise HTTPException(403, "This request must come from the Hub.")


def require_staff(request: Request, db: Db):
    same_site_mutation(request)
    token = request.cookies.get(COOKIE_NAME)
    session = db.get(StaffSession, token_hash(token)) if token else None
    if session and session.expires_at > utc_now():
        staff = db.get(Staff, session.staff_id)
        if staff and staff.active:
            return staff
    raise HTTPException(401, "Sign in to access the staff workspace.")


CurrentStaff = Annotated[Staff, Depends(require_staff)]


def staff_view(staff):
    return {"id": staff.id, "name": staff.name, "email": staff.email}


@router.post("/login", dependencies=[Depends(same_site_mutation)])
def login(data: Login, request: Request, response: Response, db: Db):
    staff = db.scalar(select(Staff).where(Staff.email == data.email.lower()))
    stored_hash = staff.password_hash if staff else DUMMY_HASH
    valid = hmac.compare_digest(password_hash(data.password, stored_hash.split(":")[0]), stored_hash)
    if not valid or not staff or not staff.active:
        raise HTTPException(401, "Email or password is incorrect.")
    token = secrets.token_urlsafe(32)
    previous = request.cookies.get(COOKIE_NAME)
    db.execute(delete(StaffSession).where(StaffSession.expires_at <= utc_now()))
    if previous:
        db.execute(delete(StaffSession).where(StaffSession.token_hash == token_hash(previous)))
    db.add(StaffSession(token_hash=token_hash(token), staff_id=staff.id, expires_at=utc_now() + SESSION_DURATION))
    db.commit()
    response.set_cookie(COOKIE_NAME, token, max_age=int(SESSION_DURATION.total_seconds()),
                        httponly=True, secure=os.getenv("HUB_SECURE_COOKIE", "0") == "1", samesite="lax")
    return staff_view(staff)


@router.get("/session")
def session(staff: CurrentStaff):
    return staff_view(staff)


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response, db: Db, _staff: CurrentStaff):
    db.execute(delete(StaffSession).where(
        StaffSession.token_hash == token_hash(request.cookies[COOKIE_NAME])))
    db.commit()
    response.delete_cookie(COOKIE_NAME)
