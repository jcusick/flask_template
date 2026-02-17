# app/main/routes.py
from flask import Blueprint, current_app, jsonify, redirect, render_template
from app.blueprints.auth.helpers import login_required


main_bp = Blueprint("main", __name__)


@main_bp.route('/')
def hello_world():  # put application's code here
    return 'Hello World!'

@main_bp.route('/index')
def index():  # put application's code here
    return 'main index page'

@main_bp.route("/healthz")
def healthz():
    return "ok", 200


@main_bp.get("/health")
def health():
    try:
        row = current_app.db.execute(
            "SELECT status, updated_at FROM app_health WHERE id = 1;"
        )
        # depending on SQLWrapper, row may be a list of dicts
        if not row:
            return jsonify(ok=False, error="app_health row missing"), 500

        data = row[0]
        if data["status"] != "ok":
            return jsonify(ok=False, status=data["status"], updated_at=data["updated_at"]), 503

        return jsonify(ok=True, status=data["status"], updated_at=data["updated_at"]), 200

    except Exception as e:
        return jsonify(ok=False, error=str(e)), 500


@main_bp.get("/protected")
@login_required
def protected():
    return jsonify(ok=True, message="You are logged in.")
