# app/__init__.py
import os
import logging
from flask import Flask
from flask_session import Session
from app.database import get_db, apply_sqlite_migrations



def create_app():
    app = Flask(__name__)

    # Basic config
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev_key_change_me")
    app.config["SESSION_PERMANENT"] = False
    app.config["SESSION_TYPE"] = "filesystem"
    Session(app)

    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s [%(name)s] %(message)s"
    )
    # Configure database
    app.db = get_db()
    apply_sqlite_migrations(app.db)

    # Register blueprints
    from app.blueprints.main import main_bp
    from app.blueprints.auth import auth_bp
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)

    return app

# This is what PythonAnywhere will import
app = create_app()
