"""
Flask Blueprints registration package.
"""

from flask import Flask
from routes.admin_routes import admin_bp
from routes.auth_routes import auth_bp
from routes.dashboard_routes import dashboard_bp


def register_blueprints(app: Flask) -> None:
    """Register all active application blueprints."""
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(admin_bp)
