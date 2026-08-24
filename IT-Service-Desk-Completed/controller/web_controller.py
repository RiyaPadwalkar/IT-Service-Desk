from flask import Blueprint, redirect, url_for

bp = Blueprint("web", __name__)


@bp.get("/")
def home():
    return redirect(url_for("frontend.login_page"))
