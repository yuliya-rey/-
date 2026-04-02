"""
Аутентификация пользователей
"""

import hashlib
import secrets
from fastapi import Request
from database import get_db

sessions = {}

def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    return f"{salt}${hashlib.sha256((password + salt).encode()).hexdigest()}"

def verify_password(password: str, hashed: str) -> bool:
    if not hashed or '$' not in hashed:
        return False
    salt, h = hashed.split('$')
    return h == hashlib.sha256((password + salt).encode()).hexdigest()

def create_session(user_id: int) -> str:
    session_id = secrets.token_urlsafe(32)
    sessions[session_id] = user_id
    return session_id

def get_current_user(request: Request):
    session_id = request.cookies.get("session_id")
    if not session_id or session_id not in sessions:
        return None
    
    user_id = sessions[session_id]
    conn = get_db()
    user = conn.execute(
        "SELECT id, email, username FROM users WHERE id = ?",
        (user_id,)
    ).fetchone()
    conn.close()
    
    return dict(user) if user else None

def logout_user(request: Request):
    session_id = request.cookies.get("session_id")
    if session_id in sessions:
        del sessions[session_id]