"""
Authentication and security helper utilities.
Provides password hashing/verification, Gmail & college email validation,
role checks, and route protection decorators.
"""

import re
from functools import wraps
from typing import Any, Callable, Dict, Optional, Tuple
from flask import flash, jsonify, redirect, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
ALLOWED_REGISTRATION_ROLES = {"student", "staff"}
ALL_USER_ROLES = {"student", "staff", "analyst", "admin"}


def is_valid_email(email: str) -> bool:
    """
    Validate email address format.
    Supports normal Gmail (e.g. user@gmail.com), college/academic domains
    (e.g. user@college.edu, user@dept.university.ac.in), and standard emails
    while rejecting malformed addresses with consecutive or edge dots.
    """
    if not email:
        return False
    cleaned = email.strip().lower()
    if not EMAIL_REGEX.match(cleaned):
        return False
    local_part, domain_part = cleaned.split("@", 1)
    if ".." in local_part or ".." in domain_part:
        return False
    if local_part.startswith(".") or local_part.endswith("."):
        return False
    if domain_part.startswith("-") or domain_part.endswith("-"):
        return False
    return True


def classify_email_domain(email: str) -> str:
    """Classify an email domain as Gmail, College/Academic, or Standard."""
    if not email or "@" not in email:
        return "Standard"
    domain = email.strip().lower().split("@", 1)[1]
    if domain in ("gmail.com", "googlemail.com"):
        return "Gmail"
    if (
        domain.endswith(".edu")
        or ".edu." in domain
        or ".ac." in domain
        or "college" in domain
        or "university" in domain
    ):
        return "College"
    return "Standard"


def validate_password_strength(password: str) -> Tuple[bool, str]:
    """
    Validate password strength:
    - At least 8 characters
    - Contains at least one letter and one number
    """
    if not password or len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if not re.search(r"[A-Za-z]", password):
        return False, "Password must include at least one letter."
    if not re.search(r"\d", password):
        return False, "Password must include at least one number."
    return True, ""


def hash_password(password: str) -> str:
    """Generate a salted PBKDF2-SHA256 password hash."""
    return generate_password_hash(password, method="pbkdf2:sha256", salt_length=16)


def verify_password(password_hash: str, password: str) -> bool:
    """Verify a plaintext password against a stored hash."""
    if not password_hash or not password:
        return False
    return check_password_hash(password_hash, password)


def get_current_user() -> Optional[Dict[str, Any]]:
    """Return current logged-in user summary from Flask session, or None."""
    user_id = session.get("user_id")
    if not user_id:
        return None
    return {
        "id": user_id,
        "full_name": session.get("user_name", "User"),
        "email": session.get("user_email", ""),
        "role": session.get("user_role", "student"),
    }


def login_required(view: Callable) -> Callable:
    """Decorator to protect routes requiring an authenticated user session."""

    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            if request.path.startswith("/api/"):
                return jsonify({"error": "Authentication required."}), 401
            flash("Please log in to access this page.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)

    return wrapped_view


def admin_required(view: Callable) -> Callable:
    """Decorator to protect routes restricted exclusively to Admin users."""

    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            if request.path.startswith("/api/"):
                return jsonify({"error": "Administrator authentication required."}), 401
            flash("Please sign in through the Admin Login portal.", "warning")
            return redirect(url_for("auth.admin_login", next=request.path))
        if session.get("user_role") != "admin":
            if request.path.startswith("/api/"):
                return jsonify({"error": "Administrator privileges required."}), 403
            flash("Access denied. Administrator privileges are required.", "danger")
            return redirect(url_for("dashboard.index"))
        return view(*args, **kwargs)

    return wrapped_view
