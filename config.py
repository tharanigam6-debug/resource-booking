import os
from dotenv import load_dotenv

# Resolve project root directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Load environment variables from .env if it exists
load_dotenv(os.path.join(BASE_DIR, ".env"))


class Config:
    """Central configuration class for the Smart Campus Flask application."""

    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-secret-key-change-in-production")
    DEBUG = os.getenv("FLASK_DEBUG", "False").lower() in ("true", "1", "yes")
    HOST = os.getenv("FLASK_HOST", "127.0.0.1")
    PORT = int(os.getenv("FLASK_PORT", "5000"))

    # Database settings (connected in Phase 2)
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_NAME = os.getenv("DB_NAME", "smart_campus")