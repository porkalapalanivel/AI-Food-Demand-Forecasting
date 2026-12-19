"""
Dashboard routes blueprint (Stage 4 landing shell; full KPIs & charts in Stage 5).
"""

from flask import Blueprint, render_template
from utils.auth_helpers import login_required

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard")
@login_required
def index():
    """Render the authenticated Green & White dashboard shell."""
    return render_template("dashboard.html", active_page="dashboard")
