"""
Main Flask application entry point for
AI-Based Food Demand Forecasting and Waste Optimization.
"""

from datetime import timedelta
from flask import Flask, redirect, session, url_for

from config import Config
from routes import register_blueprints
from utils.auth_helpers import get_current_user


def create_app() -> Flask:
    """Create and configure the Flask application instance."""
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(hours=8)
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    register_blueprints(app)

    @app.context_processor
    def inject_user():
        return {"current_user": get_current_user()}

    @app.route("/favicon.ico")
    def favicon():
        """Serve empty 204 response to prevent spurious 404 flashes from browser favicon requests."""
        return "", 204

    @app.errorhandler(404)
    def page_not_found(error):
        if "user_id" in session:
            return redirect(url_for("dashboard.index"))
        return redirect(url_for("auth.login"))

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=Config.DEBUG)
