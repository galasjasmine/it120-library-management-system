"""Library Management System - Flask application factory."""
import socket

from flask import Flask, render_template

from .config import Config
from .extensions import db
from .services import NotFoundError


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    db.init_app(app)

    from . import models  # noqa: F401  (register the tables with SQLAlchemy)
    from .cli import register_cli
    from .routes import blueprints

    for bp in blueprints:
        app.register_blueprint(bp)
    register_cli(app)

    @app.errorhandler(NotFoundError)
    def handle_not_found(exc):
        return render_template("error.html", title="Not found", message=str(exc)), 404

    @app.errorhandler(404)
    def handle_404(exc):
        return render_template("error.html", title="Page not found",
                               message="The page you requested does not exist."), 404

    @app.context_processor
    def inject_runtime_info():
        # Shown in the footer: proves which container served the page and which DB it uses.
        url = db.engine.url
        return {
            "runtime": {
                "container": socket.gethostname(),
                "db_backend": url.get_backend_name(),
                "db_host": url.host or "local file",
                "version": app.config["APP_VERSION"],
            }
        }

    return app
