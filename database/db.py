"""
Secure MySQL database connection and query utility module.
Uses connection pooling and parameterized queries to protect against SQL injection
and avoid exposing credentials in source code.
"""

from contextlib import contextmanager
from typing import Any, Optional, Tuple
import mysql.connector
from mysql.connector import Error, pooling

from config import Config

_connection_pool: Optional[pooling.MySQLConnectionPool] = None


def get_pool() -> pooling.MySQLConnectionPool:
    """Lazily initialize and return the MySQL connection pool."""
    global _connection_pool
    if _connection_pool is None:
        _connection_pool = pooling.MySQLConnectionPool(
            pool_name=Config.MYSQL_POOL_NAME,
            pool_size=Config.MYSQL_POOL_SIZE,
            pool_reset_session=True,
            **Config.get_db_config(include_database=True),
        )
    return _connection_pool


def reset_pool() -> None:
    """Reset the cached connection pool (useful after configuration changes)."""
    global _connection_pool
    _connection_pool = None


@contextmanager
def get_connection():
    """
    Context manager that acquires a connection from the pool,
    commits on clean exit, rolls back on exception, and returns it to the pool.
    """
    conn = get_pool().get_connection()
    try:
        yield conn
        if conn.in_transaction:
            conn.commit()
    except Error:
        if conn.in_transaction:
            conn.rollback()
        raise
    finally:
        conn.close()


def execute_query(
    query: str,
    params: Optional[Tuple[Any, ...]] = None,
    *,
    fetch_one: bool = False,
    fetch_all: bool = False,
    dictionary: bool = True,
    commit: bool = False,
) -> Any:
    """
    Execute a parameterized SQL query safely.

    Args:
        query: SQL statement with %s placeholders.
        params: Tuple of parameters for the SQL statement.
        fetch_one: Return a single row if True.
        fetch_all: Return all matching rows if True.
        dictionary: Return rows as dicts instead of tuples.
        commit: Commit transaction after execution (for INSERT/UPDATE/DELETE).

    Returns:
        Query result row(s), lastrowid on INSERT with commit=True, or rowcount.
    """
    with get_connection() as conn:
        cursor = conn.cursor(dictionary=dictionary)
        try:
            cursor.execute(query, params or ())
            if fetch_one:
                return cursor.fetchone()
            if fetch_all:
                return cursor.fetchall()
            if commit:
                conn.commit()
                return cursor.lastrowid if cursor.lastrowid else cursor.rowcount
            return cursor.rowcount
        finally:
            cursor.close()


def _split_sql_statements(sql_script: str) -> list[str]:
    """Split a SQL script into individual statements, respecting string literals and comments."""
    statements = []
    current = []
    in_single_quote = False
    in_double_quote = False
    i = 0
    length = len(sql_script)

    while i < length:
        ch = sql_script[i]

        # Skip line comments (-- ...) when outside quotes
        if not in_single_quote and not in_double_quote and ch == "-" and i + 1 < length and sql_script[i + 1] == "-":
            while i < length and sql_script[i] != "\n":
                i += 1
            continue

        # Handle escaped characters inside quotes
        if (in_single_quote or in_double_quote) and ch == "\\" and i + 1 < length:
            current.append(ch)
            current.append(sql_script[i + 1])
            i += 2
            continue

        if ch == "'" and not in_double_quote:
            in_single_quote = not in_single_quote
        elif ch == '"' and not in_single_quote:
            in_double_quote = not in_double_quote
        elif ch == ";" and not in_single_quote and not in_double_quote:
            stmt = "".join(current).strip()
            if stmt:
                statements.append(stmt)
            current = []
            i += 1
            continue

        current.append(ch)
        i += 1

    tail = "".join(current).strip()
    if tail:
        statements.append(tail)
    return statements


def execute_sql_script(sql_file_path: str, include_database: bool = False) -> int:
    """
    Execute a .sql file containing multiple statements (e.g., schema.sql or seed_data.sql).
    Uses a direct connection configured via environment variables.
    Returns the number of statements executed.
    """
    with open(sql_file_path, "r", encoding="utf-8-sig") as f:
        sql_script = f.read().lstrip("\ufeff")

    statements = _split_sql_statements(sql_script)
    conn = mysql.connector.connect(**Config.get_db_config(include_database=include_database))
    try:
        cursor = conn.cursor()
        try:
            for stmt in statements:
                cursor.execute(stmt)
                if cursor.with_rows:
                    cursor.fetchall()
            conn.commit()
            return len(statements)
        except Error:
            conn.rollback()
            raise
        finally:
            cursor.close()
    finally:
        conn.close()


def initialize_database() -> Tuple[bool, str]:
    """Create schema and load sample seed data from database/schema.sql and database/seed_data.sql."""
    schema_path = Config.BASE_DIR / "database" / "schema.sql"
    seed_path = Config.BASE_DIR / "database" / "seed_data.sql"
    try:
        schema_count = execute_sql_script(str(schema_path), include_database=False)
        seed_count = execute_sql_script(str(seed_path), include_database=True)
        reset_pool()
        ok, msg = test_connection()
        if not ok:
            return False, msg
        return True, f"Executed {schema_count} schema statements and {seed_count} seed statements. {msg}"
    except Error as exc:
        return False, f"MySQL initialization error (errno={exc.errno}): {exc.msg}"
    except Exception as exc:
        return False, f"Unexpected initialization error: {exc}"


def test_connection() -> Tuple[bool, str]:
    """
    Test connectivity to the configured MySQL database.
    Returns (success, message) without exposing sensitive credentials.
    """
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute("SELECT DATABASE(), VERSION()")
                row = cursor.fetchone()
                db_name = row[0] if row else Config.MYSQL_DATABASE
                version = row[1] if row and len(row) > 1 else "Unknown"
                return True, f"Connected to MySQL ({version}), active database: '{db_name}'."
            finally:
                cursor.close()
    except Error as exc:
        return False, f"MySQL connection error (errno={exc.errno}): {exc.msg}"
    except Exception as exc:
        return False, f"Unexpected database error: {exc}"


def sync_users_role_enum() -> Tuple[bool, str]:
    """Ensure the MySQL users.role ENUM includes admin, student, staff, and analyst."""
    try:
        execute_query(
            """
            ALTER TABLE users
            MODIFY COLUMN role ENUM('admin', 'student', 'staff', 'analyst')
            NOT NULL DEFAULT 'student'
            """,
            commit=True,
        )
        return True, "Synchronized 'users.role' ENUM to ('admin', 'student', 'staff', 'analyst')."
    except Error as exc:
        return False, f"Failed to update users.role ENUM (errno={exc.errno}): {exc.msg}"


def create_admin_from_env() -> Tuple[bool, str]:
    """
    Provision or update an Admin account using ADMIN_EMAIL / ADMIN_PASSWORD from .env.
    Never stores hardcoded passwords in source code.
    """
    from utils.auth_helpers import hash_password, is_valid_email, validate_password_strength

    email = Config.ADMIN_EMAIL
    password = Config.ADMIN_PASSWORD
    full_name = Config.ADMIN_NAME or "System Administrator"

    if not email or not password:
        return False, "Set ADMIN_EMAIL and ADMIN_PASSWORD in .env before creating an admin user."
    if not is_valid_email(email):
        return False, "ADMIN_EMAIL in .env is not a valid email address."
    ok_pw, pw_err = validate_password_strength(password)
    if not ok_pw:
        return False, f"ADMIN_PASSWORD in .env is too weak: {pw_err}"

    try:
        sync_users_role_enum()
        existing = execute_query(
            "SELECT id FROM users WHERE email = %s LIMIT 1",
            (email,),
            fetch_one=True,
        )
        pw_hash = hash_password(password)
        if existing:
            execute_query(
                """
                UPDATE users
                SET full_name = %s, password_hash = %s, role = 'admin', is_active = 1
                WHERE id = %s
                """,
                (full_name, pw_hash, existing["id"]),
                commit=True,
            )
            return True, f"Updated existing Admin user '{email}'."

        execute_query(
            """
            INSERT INTO users (full_name, email, password_hash, role, is_active)
            VALUES (%s, %s, %s, 'admin', 1)
            """,
            (full_name, email, pw_hash),
            commit=True,
        )
        return True, f"Created Admin user '{email}'."
    except Error as exc:
        return False, f"MySQL error provisioning admin (errno={exc.errno}): {exc.msg}"


if __name__ == "__main__":
    import sys

    if "--init" in sys.argv:
        ok, msg = initialize_database()
    elif "--migrate-users" in sys.argv:
        ok, msg = sync_users_role_enum()
    elif "--create-admin" in sys.argv:
        ok, msg = create_admin_from_env()
    else:
        ok, msg = test_connection()
    print(f"[{'OK' if ok else 'ERROR'}] {msg}")
    sys.exit(0 if ok else 1)
