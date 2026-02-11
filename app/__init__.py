# app/__init__.py
import os
from flask import Flask
from flask_session import Session


from app.core import core_bp


def create_app():
    the_app = Flask(__name__)

    # Basic config
    the_app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev_key_change_me")
    the_app.config["SESSION_PERMANENT"] = False
    the_app.config["SESSION_TYPE"] = "filesystem"
    Session(the_app)

    # Register blueprints
    the_app.register_blueprint(core_bp)


    return the_app


# This is what PythonAnywhere will import
app = create_app()