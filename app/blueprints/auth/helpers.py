from functools import wraps
from flask import session, redirect, url_for, request

from datetime import datetime, timedelta, timezone

import hashlib
def login_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("auth.login", next=request.path))
        return view_func(*args, **kwargs)
    return wrapped


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)

def _to_sqlite_dt(dt: datetime) -> str:
    # store as ISO-like text; SQLite lexicographic compares work if consistent
    return dt.replace(microsecond=0).isoformat()

def _hash_token(token: str) -> str:
    # one-way hash for storage
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
