"""
Authentication routes blueprint (Module 1: Student/Staff Login, Registration,
Separate Admin Login, and Logout).
"""

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from mysql.connector import Error

from database.db import execute_query
from utils.auth_helpers import (
    ALLOWED_REGISTRATION_ROLES,
    classify_email_domain,
    hash_password,
    is_valid_email,
    validate_password_strength,
    verify_password,
)

auth_bp = Blueprint("auth", __name__)


def _is_safe_redirect(target: str) -> bool:
    """Allow only relative internal paths for post-login redirect."""
    return bool(target and target.startswith("/") and not target.startswith("//"))


@auth_bp.route("/")
def home():
    """Redirect root requests based on active session role."""
    if "user_id" in session:
        if session.get("user_role") == "admin":
            return redirect(url_for("admin.manage_users"))
        return redirect(url_for("dashboard.index"))
    return redirect(url_for("auth.login"))


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Handle Student, Staff, and Analyst login against the MySQL users table."""
    if "user_id" in session:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        next_url = request.form.get("next", "") or request.args.get("next", "")

        if not email or not password:
            flash("Please enter both your email address and password.", "danger")
            return render_template("auth/login.html", email=email, next_url=next_url), 400

        if not is_valid_email(email):
            flash("Please enter a valid email address.", "danger")
            return render_template("auth/login.html", email=email, next_url=next_url), 400

        try:
            user = execute_query(
                """
                SELECT id, full_name, email, password_hash, role, is_active
                FROM users
                WHERE email = %s
                LIMIT 1
                """,
                (email,),
                fetch_one=True,
            )
        except Error:
            flash("Unable to connect to the database. Please try again shortly.", "danger")
            return render_template("auth/login.html", email=email, next_url=next_url), 500

        if not user or not verify_password(user["password_hash"], password):
            flash("Invalid email or password. Please check your credentials.", "danger")
            return render_template("auth/login.html", email=email, next_url=next_url), 401

        if user["role"] == "admin":
            flash("Administrators must sign in through the separate Admin Login portal.", "warning")
            return render_template("auth/login.html", email=email, next_url=next_url), 403

        if not user.get("is_active", 1):
            flash("Your account has been deactivated. Contact an administrator.", "danger")
            return render_template("auth/login.html", email=email, next_url=next_url), 403

        session.clear()
        session.permanent = True
        session["user_id"] = user["id"]
        session["user_name"] = user["full_name"]
        session["user_email"] = user["email"]
        session["user_role"] = user["role"]

        flash(f"Welcome back, {user['full_name']}!", "success")
        if _is_safe_redirect(next_url):
            return redirect(next_url)
        return redirect(url_for("dashboard.index"))

    return render_template("auth/login.html", email="", next_url=request.args.get("next", ""))


@auth_bp.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    """Separate secure Admin login portal restricted strictly to admin accounts."""
    if "user_id" in session:
        if session.get("user_role") == "admin":
            return redirect(url_for("admin.manage_users"))
        flash("You are signed in as a standard user. Sign out first to access Admin Login.", "warning")
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        next_url = request.form.get("next", "") or request.args.get("next", "")

        if not email or not password:
            flash("Please enter your administrator email and password.", "danger")
            return render_template("auth/admin_login.html", email=email, next_url=next_url), 400

        if not is_valid_email(email):
            flash("Please enter a valid administrator email address.", "danger")
            return render_template("auth/admin_login.html", email=email, next_url=next_url), 400

        try:
            user = execute_query(
                """
                SELECT id, full_name, email, password_hash, role, is_active
                FROM users
                WHERE email = %s
                LIMIT 1
                """,
                (email,),
                fetch_one=True,
            )
        except Error:
            flash("Unable to connect to the database. Please try again shortly.", "danger")
            return render_template("auth/admin_login.html", email=email, next_url=next_url), 500

        if not user or not verify_password(user["password_hash"], password):
            flash("Invalid administrator email or password.", "danger")
            return render_template("auth/admin_login.html", email=email, next_url=next_url), 401

        if user["role"] != "admin":
            flash("Access denied. This login portal is restricted to Administrators.", "danger")
            return render_template("auth/admin_login.html", email=email, next_url=next_url), 403

        if not user.get("is_active", 1):
            flash("This administrator account is inactive.", "danger")
            return render_template("auth/admin_login.html", email=email, next_url=next_url), 403

        session.clear()
        session.permanent = True
        session["user_id"] = user["id"]
        session["user_name"] = user["full_name"]
        session["user_email"] = user["email"]
        session["user_role"] = user["role"]

        flash(f"Welcome, Administrator {user['full_name']}!", "success")
        if _is_safe_redirect(next_url):
            return redirect(next_url)
        return redirect(url_for("admin.manage_users"))

    return render_template("auth/admin_login.html", email="", next_url=request.args.get("next", ""))


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """
    Handle Student & Staff registration with support for Gmail, college emails,
    and standard email addresses using salted password hashing.
    """
    if "user_id" in session:
        return redirect(url_for("dashboard.index"))

    form_data = {"full_name": "", "email": "", "role": "student"}

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        role = request.form.get("role", "student").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        form_data = {
            "full_name": full_name,
            "email": email,
            "role": role if role in ALLOWED_REGISTRATION_ROLES else "student",
        }

        if len(full_name) < 2:
            flash("Full name must be at least 2 characters long.", "danger")
            return render_template("auth/register.html", form_data=form_data), 400

        if not is_valid_email(email):
            flash("Please provide a valid Gmail, college, or standard email address.", "danger")
            return render_template("auth/register.html", form_data=form_data), 400

        if role not in ALLOWED_REGISTRATION_ROLES:
            flash("Invalid role selected. Please choose Student or Staff.", "danger")
            return render_template("auth/register.html", form_data=form_data), 400

        is_strong, pw_error = validate_password_strength(password)
        if not is_strong:
            flash(pw_error, "danger")
            return render_template("auth/register.html", form_data=form_data), 400

        if password != confirm_password:
            flash("Passwords do not match. Please re-enter them.", "danger")
            return render_template("auth/register.html", form_data=form_data), 400

        try:
            existing = execute_query(
                "SELECT id FROM users WHERE email = %s LIMIT 1",
                (email,),
                fetch_one=True,
            )
            if existing:
                flash("An account with this email already exists. Please log in.", "warning")
                return render_template("auth/register.html", form_data=form_data), 409

            password_hash = hash_password(password)
            execute_query(
                """
                INSERT INTO users (full_name, email, password_hash, role, is_active)
                VALUES (%s, %s, %s, %s, 1)
                """,
                (full_name, email, password_hash, role),
                commit=True,
            )
        except Error:
            flash("Registration failed due to a database error. Please try again.", "danger")
            return render_template("auth/register.html", form_data=form_data), 500

        email_kind = classify_email_domain(email)
        flash(
            f"{role.capitalize()} account created successfully ({email_kind} email verified)! Please log in.",
            "success",
        )
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", form_data=form_data)


@auth_bp.route("/logout", methods=["GET", "POST"])
def logout():
    """Clear user session and redirect to the appropriate login screen."""
    was_admin = session.get("user_role") == "admin"
    session.clear()
    flash("You have been logged out successfully.", "success")
    if was_admin:
        return redirect(url_for("auth.admin_login"))
    return redirect(url_for("auth.login"))
