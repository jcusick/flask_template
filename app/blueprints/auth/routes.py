from flask import current_app, request, session, redirect, url_for, render_template, render_template_string
from werkzeug.security import generate_password_hash, check_password_hash

from . import auth_bp

# --- Minimal inline templates so you can test immediately ---
# Replace these with real templates later.
REGISTER_HTML = """
<h1>Register</h1>
<form method="post">
  <label>Email <input name="email" type="email" required></label><br>
  <label>Password <input name="password" type="password" required></label><br>
  <label>Display name <input name="display_name" type="text"></label><br>
  <button type="submit">Create account</button>
</form>
{% if error %}<p style="color:red">{{ error }}</p>{% endif %}
"""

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
    return render_template_string(REGISTER_HTML, error=None)

@auth_bp.post("/register")
def register_post():
    email = (request.form.get("email") or "").strip().lower()
    password = request.form.get("password") or ""
    display_name = (request.form.get("display_name") or "").strip() or None

    if not email or not password:
        return render_template_string(REGISTER_HTML, error="Email and password are required."), 400

    # Check if user already exists
    existing = _db().execute("SELECT id FROM users WHERE email = ?", email)
    if existing:
        return render_template_string(REGISTER_HTML, error="Email already registered."), 400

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
