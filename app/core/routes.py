# app/core/routes.py
from flask import Blueprint, redirect, render_template

core_bp = Blueprint("core", __name__)


@core_bp.route('/')
def hello_world():  # put application's code here
    return 'Hello World!'


@core_bp.route("/healthz")
def healthz():
    return "ok", 200

