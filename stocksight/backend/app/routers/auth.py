import json
import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from app.db import get_conn
from app.schemas import (
    ChangePasswordRequest,
    DeleteAccountRequest,
    LoginRequest,
    Preferences,
    RegisterRequest,
    UpdateProfileRequest,
    UserOut,
)
from app.security import (
    check_login,
    create_session,
    destroy_other_sessions,
    destroy_session,
    get_current_user,
    hash_password,
    login_limiter,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def _password_hash(user_id: int) -> str:
    with get_conn() as conn:
        return conn.execute("SELECT password_hash FROM users WHERE id = ?", (user_id,)).fetchone()["password_hash"]


@router.post("/register", response_model=UserOut, status_code=201)
def register(body: RegisterRequest, response: Response):
    pw_hash = hash_password(body.password)
    try:
        with get_conn() as conn:
            cur = conn.execute(
                "INSERT INTO users (email, display_name, password_hash) VALUES (?, ?, ?)",
                (body.email, body.display_name, pw_hash),
            )
            user_id = cur.lastrowid
            conn.execute(
                "INSERT INTO user_settings (user_id, preferences) VALUES (?, ?)",
                (user_id, (body.preferences or Preferences()).model_dump_json()),
            )
            row = conn.execute("SELECT id, email, display_name, created_at FROM users WHERE id = ?", (user_id,)).fetchone()
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    create_session(response, user_id)
    return UserOut(**dict(row))


@router.post("/login", response_model=UserOut)
def login(body: LoginRequest, request: Request, response: Response):
    email = body.email.strip().lower()
    key = f"{_client_ip(request)}|{email}"
    login_limiter.check(key)
    with get_conn() as conn:
        row = conn.execute(
            "SELECT id, email, display_name, created_at, password_hash FROM users WHERE email = ?", (email,)
        ).fetchone()
    if not check_login(body.password, row["password_hash"] if row else None):
        login_limiter.fail(key)
        raise HTTPException(status_code=401, detail="Incorrect email or password.")
    login_limiter.reset(key)
    create_session(response, row["id"])
    return UserOut(id=row["id"], email=row["email"], display_name=row["display_name"], created_at=row["created_at"])


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response):
    destroy_session(request, response)
    response.status_code = 204
    return response


@router.get("/me", response_model=UserOut)
def me(user: dict = Depends(get_current_user)):
    return UserOut(**user)


@router.patch("/me", response_model=UserOut)
def update_profile(body: UpdateProfileRequest, user: dict = Depends(get_current_user)):
    updates = {}
    if body.display_name is not None:
        name = body.display_name.strip()
        if not name:
            raise HTTPException(status_code=422, detail="Display name cannot be blank.")
        updates["display_name"] = name
    if body.email is not None and body.email != user["email"]:
        if not body.current_password or not verify_password(body.current_password, _password_hash(user["id"])):
            raise HTTPException(status_code=403, detail="Enter your current password to change your email.")
        updates["email"] = body.email
    if updates:
        try:
            with get_conn() as conn:
                sets = ", ".join(f"{k} = ?" for k in updates)
                conn.execute(f"UPDATE users SET {sets} WHERE id = ?", (*updates.values(), user["id"]))
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=409, detail="That email is already used by another account.")
    with get_conn() as conn:
        row = conn.execute("SELECT id, email, display_name, created_at FROM users WHERE id = ?", (user["id"],)).fetchone()
    return UserOut(**dict(row))


@router.post("/change-password", status_code=204)
def change_password(body: ChangePasswordRequest, request: Request, user: dict = Depends(get_current_user)):
    if not verify_password(body.current_password, _password_hash(user["id"])):
        raise HTTPException(status_code=403, detail="Current password is incorrect.")
    with get_conn() as conn:
        conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hash_password(body.new_password), user["id"]))
    destroy_other_sessions(user["id"], request)
    return Response(status_code=204)


@router.delete("/me", status_code=204)
def delete_account(body: DeleteAccountRequest, request: Request, response: Response, user: dict = Depends(get_current_user)):
    if not verify_password(body.password, _password_hash(user["id"])):
        raise HTTPException(status_code=403, detail="Password is incorrect.")
    with get_conn() as conn:
        conn.execute("DELETE FROM users WHERE id = ?", (user["id"],))
    destroy_session(request, response)
    response.status_code = 204
    return response


# ---------------------------------------------------------------- preferences
prefs_router = APIRouter(prefix="/api/preferences", tags=["preferences"])


def load_preferences(user_id: int) -> Preferences:
    with get_conn() as conn:
        row = conn.execute("SELECT preferences FROM user_settings WHERE user_id = ?", (user_id,)).fetchone()
    if row is None:
        return Preferences()
    stored = json.loads(row["preferences"])
    try:
        return Preferences(**stored)
    except ValueError:
        # Keep every stored field that is still valid; reset the rest to defaults.
        good = {}
        for key, value in stored.items():
            try:
                Preferences(**{key: value})
                good[key] = value
            except ValueError:
                pass
        return Preferences(**good)


@prefs_router.get("", response_model=Preferences)
def get_preferences(user: dict = Depends(get_current_user)):
    return load_preferences(user["id"])


@prefs_router.put("", response_model=Preferences)
def save_preferences(body: Preferences, user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO user_settings (user_id, preferences, updated_at) VALUES (?, ?, datetime('now'))
               ON CONFLICT(user_id) DO UPDATE SET preferences = excluded.preferences, updated_at = excluded.updated_at""",
            (user["id"], body.model_dump_json()),
        )
    return body
