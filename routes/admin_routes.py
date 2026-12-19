"""
Admin User Management routes blueprint.
Protected exclusively by @admin_required.
"""

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from mysql.connector import Error

from database.db import execute_query
from utils.auth_helpers import (
    ALL_USER_ROLES,
    admin_required,
    classify_email_domain,
    hash_password,
    is_valid_email,
    validate_password_strength,
)

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/")
@admin_required
def index():
    """Redirect /admin to user management console."""
    return redirect(url_for("admin.manage_users"))


@admin_bp.route("/users")
@admin_required
def manage_users():
    """Display and filter all registered users for administration."""
    search = request.args.get("search", "").strip()
    role_filter = request.args.get("role", "").strip().lower()
    status_filter = request.args.get("status", "").strip().lower()

    where_clauses = []
    params = []

    if search:
        where_clauses.append("(full_name LIKE %s OR email LIKE %s)")
        like_term = f"%{search}%"
        params.extend([like_term, like_term])

    if role_filter in ALL_USER_ROLES:
        where_clauses.append("role = %s")
        params.append(role_filter)

    if status_filter == "active":
        where_clauses.append("is_active = 1")
    elif status_filter == "inactive":
        where_clauses.append("is_active = 0")

    where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

    users = execute_query(
        f"""
        SELECT id, full_name, email, role, is_active, created_at
        FROM users
        {where_sql}
        ORDER BY created_at DESC, id DESC
        """,
        tuple(params),
        fetch_all=True,
    ) or []

    for u in users:
        u["email_type"] = classify_email_domain(u["email"])

    all_stats_rows = execute_query(
        "SELECT role, is_active FROM users",
        fetch_all=True,
    ) or []

    stats = {
        "total": len(all_stats_rows),
        "active": sum(1 for r in all_stats_rows if r["is_active"] == 1),
        "student": sum(1 for r in all_stats_rows if r["role"] == "student"),
        "staff": sum(1 for r in all_stats_rows if r["role"] == "staff"),
        "analyst": sum(1 for r in all_stats_rows if r["role"] == "analyst"),
        "admin": sum(1 for r in all_stats_rows if r["role"] == "admin"),
    }

    return render_template(
        "admin/users.html",
        active_page="admin_users",
        users=users,
        stats=stats,
        search=search,
        role_filter=role_filter,
        status_filter=status_filter,
    )


@admin_bp.route("/users/create", methods=["POST"])
@admin_required
def create_user():
    """Allow Admin to create a new user account with any valid role."""
    full_name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip().lower()
    role = request.form.get("role", "student").strip().lower()
    password = request.form.get("password", "")

    if len(full_name) < 2:
        flash("Full name must be at least 2 characters.", "danger")
        return redirect(url_for("admin.manage_users"))

    if not is_valid_email(email):
        flash("Please enter a valid email address.", "danger")
        return redirect(url_for("admin.manage_users"))

    if role not in ALL_USER_ROLES:
        flash("Invalid role specified.", "danger")
        return redirect(url_for("admin.manage_users"))

    ok_pw, pw_err = validate_password_strength(password)
    if not ok_pw:
        flash(pw_err, "danger")
        return redirect(url_for("admin.manage_users"))

    try:
        existing = execute_query(
            "SELECT id FROM users WHERE email = %s LIMIT 1",
            (email,),
            fetch_one=True,
        )
        if existing:
            flash(f"A user with email '{email}' already exists.", "warning")
            return redirect(url_for("admin.manage_users"))

        execute_query(
            """
            INSERT INTO users (full_name, email, password_hash, role, is_active)
            VALUES (%s, %s, %s, %s, 1)
            """,
            (full_name, email, hash_password(password), role),
            commit=True,
        )
        flash(f"User '{full_name}' ({role}) created successfully.", "success")
    except Error:
        flash("Failed to create user due to a database error.", "danger")

    return redirect(url_for("admin.manage_users"))


@admin_bp.route("/users/<int:user_id>/role", methods=["POST"])
@admin_required
def update_user_role(user_id: int):
    """Allow Admin to update another user's role."""
    new_role = request.form.get("role", "").strip().lower()
    if new_role not in ALL_USER_ROLES:
        flash("Invalid role selection.", "danger")
        return redirect(url_for("admin.manage_users"))

    if user_id == session.get("user_id") and new_role != "admin":
        flash("You cannot remove your own Administrator role while logged in.", "warning")
        return redirect(url_for("admin.manage_users"))

    try:
        target = execute_query(
            "SELECT id, full_name FROM users WHERE id = %s LIMIT 1",
            (user_id,),
            fetch_one=True,
        )
        if not target:
            flash("User not found.", "danger")
            return redirect(url_for("admin.manage_users"))

        execute_query(
            "UPDATE users SET role = %s WHERE id = %s",
            (new_role, user_id),
            commit=True,
        )
        flash(f"Updated role for '{target['full_name']}' to {new_role}.", "success")
    except Error:
        flash("Unable to update user role.", "danger")

    return redirect(url_for("admin.manage_users"))


@admin_bp.route("/users/<int:user_id>/toggle-status", methods=["POST"])
@admin_required
def toggle_user_status(user_id: int):
    """Allow Admin to activate or deactivate a user account."""
    if user_id == session.get("user_id"):
        flash("You cannot deactivate your own active Administrator account.", "warning")
        return redirect(url_for("admin.manage_users"))

    try:
        target = execute_query(
            "SELECT id, full_name, is_active FROM users WHERE id = %s LIMIT 1",
            (user_id,),
            fetch_one=True,
        )
        if not target:
            flash("User not found.", "danger")
            return redirect(url_for("admin.manage_users"))

        new_status = 0 if target["is_active"] == 1 else 1
        execute_query(
            "UPDATE users SET is_active = %s WHERE id = %s",
            (new_status, user_id),
            commit=True,
        )
        state_label = "activated" if new_status == 1 else "deactivated"
        flash(f"Account for '{target['full_name']}' has been {state_label}.", "success")
    except Error:
        flash("Unable to update account status.", "danger")

    return redirect(url_for("admin.manage_users"))


@admin_bp.route("/users/<int:user_id>/delete", methods=["POST"])
@admin_required
def delete_user(user_id: int):
    """Allow Admin to delete a user account (excluding self)."""
    if user_id == session.get("user_id"):
        flash("You cannot delete your own Administrator account while signed in.", "warning")
        return redirect(url_for("admin.manage_users"))

    try:
        target = execute_query(
            "SELECT id, full_name FROM users WHERE id = %s LIMIT 1",
            (user_id,),
            fetch_one=True,
        )
        if not target:
            flash("User not found.", "danger")
            return redirect(url_for("admin.manage_users"))

        execute_query("DELETE FROM users WHERE id = %s", (user_id,), commit=True)
        flash(f"User '{target['full_name']}' has been deleted.", "success")
    except Error:
        flash("Unable to delete user due to a database constraint.", "danger")

    return redirect(url_for("admin.manage_users"))
