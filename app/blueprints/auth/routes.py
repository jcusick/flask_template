from flask import current_app, request, session, redirect, url_for, render_template
from werkzeug.security import generate_password_hash, check_password_hash
import secrets
from .helpers import _hash_token, _to_sqlite_dt, _utc_now

from . import auth_bp
from datetime import timedelta

def _db():
    return current_app.db

def get_current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    rows = _db().execute("SELECT id, email, display_name FROM users WHERE id = ?", user_id)
    return rows[0] if rows else None

@auth_bp.get("/register")
def register_form():
    return render_template("auth/register.html", error=None)

@auth_bp.post("/register")
def register_post():
    email = (request.form.get("email") or "").strip().lower()
    password = request.form.get("password") or ""
    display_name = (request.form.get("display_name") or "").strip() or None

    if not email or not password:
        return render_template("auth/register.html", error="Email and password are required."), 400

    # Check if user already exists
    existing = _db().execute("SELECT id FROM users WHERE email = ?", email)
    if existing:
        return render_template("auth/register.html", error="Email already registered."), 400

    # Create user
    _db().execute(
        "INSERT INTO users (email, display_name) VALUES (?, ?)",
        email, display_name
    )

    # Fetch user id (simple SQLite way)
    user = _db().execute("SELECT id FROM users WHERE email = ?", email)
    user_id = user[0]["id"]

    # Create password identity
    pw_hash = generate_password_hash(password)
    _db().execute(
        "INSERT INTO auth_identities (user_id, provider, email, password_hash) VALUES (?, 'password', ?, ?)",
        user_id, email, pw_hash
    )

    session["user_id"] = user_id
    next_url = request.args.get("next") or url_for("main.index")
    return redirect(next_url)

@auth_bp.get("/login")
def login():
    # return render_template_string(LOGIN_HTML, error=None)
    return render_template("auth/login.html", error=None)

@auth_bp.post("/login")
def login_post():
    email = (request.form.get("email") or "").strip().lower()
    password = request.form.get("password") or ""

    if not email or not password:
        # return render_template_string(LOGIN_HTML, error="Email and password are required."), 400
        return render_template("auth/login.html", error="Email and password are required."), 400

    # Find password identity by email
    rows = _db().execute("""
        SELECT ai.user_id, ai.password_hash
        FROM auth_identities ai
        WHERE ai.provider = 'password' AND ai.email = ?
        LIMIT 1
    """, email)

    if not rows:
        # return render_template_string(LOGIN_HTML, error="Invalid email or password."), 401
        return render_template("auth/login.html", error="Invalid email or password."), 401

    user_id = rows[0]["user_id"]
    pw_hash = rows[0]["password_hash"]

    if not pw_hash or not check_password_hash(pw_hash, password):
        #return render_template_string(LOGIN_HTML, error="Invalid email or password."), 401
        return render_template("auth/login.html", error="Invalid email or password."), 401


    session["user_id"] = user_id
    next_url = request.args.get("next") or url_for("main.index")
    return redirect(next_url)

@auth_bp.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("main.index"))

from flask import current_app

@auth_bp.get("/debug-template-paths")
def debug_template_paths():
    return {"searchpath": current_app.jinja_loader.searchpath}

@auth_bp.get("/password-reset")
def password_reset_request_form():
    # You can use render_template("auth/password_reset_request.html") later
    return render_template("auth/reset_request.html", message=None)

@auth_bp.post("/password-reset")
def password_reset_request_post():
    email = (request.form.get("email") or "").strip().lower()

    # Always respond the same to avoid email enumeration
    generic_msg = "If the email exists, you'll get a reset link."

    if not email:
        return render_template("auth/reset_request.html", message=generic_msg)

    # Find user by email
    rows = current_app.db.execute("SELECT id FROM users WHERE email = ?", email)
    if not rows:
        return render_template("auth/reset_request.html", message=generic_msg)

    user_id = rows[0]["id"]

    # Create one-time token, store only hash
    token = secrets.token_urlsafe(32)
    token_hash = _hash_token(token)

    expires_at = _to_sqlite_dt(_utc_now() + timedelta(minutes=30))

    current_app.db.execute(
        "INSERT INTO password_reset_tokens (user_id, token_hash, expires_at) VALUES (?, ?, ?)",
        user_id, token_hash, expires_at
    )

    # For now: print link to console (dev mode)
    reset_link = url_for("auth.password_reset_form", token=token, _external=True)
    current_app.logger.warning("PASSWORD RESET LINK for %s: %s", email, reset_link)

    return render_template("auth/reset_request.html", message=generic_msg)


@auth_bp.get("/password-reset/<token>")
def password_reset_form(token: str):
    # You can validate token here and show friendly error if invalid/expired
    return render_template("auth/reset_form.html", error=None)

@auth_bp.post("/password-reset/<token>")
def password_reset_post(token: str):
    new_password = request.form.get("password") or ""
    if len(new_password) < 8:
        return render_template("auth/reset_form.html", error="Password must be at least 8 characters.")

    token_hash = _hash_token(token)
    now = _to_sqlite_dt(_utc_now())

    # Find token record, ensure not used and not expired
    rows = current_app.db.execute("""
        SELECT id, user_id, expires_at, used_at
        FROM password_reset_tokens
        WHERE token_hash = ?
        LIMIT 1
    """, token_hash)

    if not rows:
        return render_template("auth/reset_form.html", error="Invalid or expired reset link."), 400

    rec = rows[0]
    if rec["used_at"] is not None:
        return render_template("auth/reset_form.html", error="This reset link has already been used."), 400

    # Expiry check (string compare works with ISO timestamps if consistent)
    if rec["expires_at"] <= now:
        return render_template("auth/reset_form.html", error="Reset link expired. Request a new one."), 400

    user_id = rec["user_id"]

    # Update password hash in auth_identities (provider=password)
    pw_hash = generate_password_hash(new_password)
    updated = current_app.db.execute("""
        UPDATE auth_identities
        SET password_hash = ?
        WHERE user_id = ? AND provider = 'password'
    """, pw_hash, user_id)

    if updated == 0:
        # Edge case: user exists but no password identity
        return render_template("auth/reset_form.html", error="Password identity not found for this account."), 500

    # Mark token as used (one-time)
    current_app.db.execute(
        "UPDATE password_reset_tokens SET used_at = ? WHERE id = ?",
        now, rec["id"]
    )

    # Optional: log them in automatically
    session["user_id"] = user_id

    return redirect(url_for("main.index"))
