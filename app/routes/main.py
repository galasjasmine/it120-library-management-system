"""CONTROLLER: dashboard and the /health endpoint."""
import socket

from flask import Blueprint, jsonify, render_template
from sqlalchemy import text

from ..extensions import db
from ..services import get_library_service

bp = Blueprint("main", __name__)


@bp.route("/")
def dashboard():
    service = get_library_service()
    return render_template(
        "dashboard.html",
        stats=service.dashboard_stats(),
        recent_loans=service.recent_loans(),
        overdue_loans=service.overdue_loans(),
    )


@bp.route("/health")
def health():
    """Used by Docker's HEALTHCHECK and to prove the web container can reach the db."""
    try:
        db.session.execute(text("SELECT 1"))
        database = "connected"
        status_code = 200
    except Exception as exc:  # noqa: BLE001 - report any DB failure
        database = f"error: {exc.__class__.__name__}"
        status_code = 503
    return jsonify(
        status="ok" if status_code == 200 else "degraded",
        database=database,
        database_host=db.engine.url.host,
        container=socket.gethostname(),
    ), status_code
