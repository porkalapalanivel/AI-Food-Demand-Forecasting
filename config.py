"""
Application configuration module.
Loads sensitive settings exclusively from environment variables (.env).
"""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    """Base configuration class for Flask, MySQL, and ML paths."""

    BASE_DIR = BASE_DIR

    # Flask settings
    SECRET_KEY = os.getenv("SECRET_KEY") or os.urandom(32).hex()
    DEBUG = os.getenv("FLASK_DEBUG", "False").lower() in ("true", "1", "yes")

    # MySQL settings (never hardcode passwords in source code)
    MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
    MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
    MYSQL_USER = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
    MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "food_demand_forecasting")
    MYSQL_POOL_NAME = os.getenv("MYSQL_POOL_NAME", "food_demand_pool")
    MYSQL_POOL_SIZE = int(os.getenv("MYSQL_POOL_SIZE", "5"))

    # File system paths
    DATA_RAW_DIR = BASE_DIR / "data" / "raw"
    DATA_PROCESSED_DIR = BASE_DIR / "data" / "processed"
    MODEL_DIR = BASE_DIR / "ml" / "models"
    UPLOAD_FOLDER = DATA_RAW_DIR
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10 MB max upload size

    # Admin bootstrap settings (configured via .env, never hardcoded)
    ADMIN_NAME = os.getenv("ADMIN_NAME", "System Administrator")
    ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "").strip().lower()
    ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")

    @classmethod
    def get_db_config(cls, include_database: bool = True) -> dict:
        """Return MySQL connection configuration dictionary."""
        cfg = {
            "host": cls.MYSQL_HOST,
            "port": cls.MYSQL_PORT,
            "user": cls.MYSQL_USER,
            "password": cls.MYSQL_PASSWORD,
            "charset": "utf8mb4",
            "collation": "utf8mb4_unicode_ci",
            "autocommit": False,
        }
        if include_database:
            cfg["database"] = cls.MYSQL_DATABASE
        return cfg
