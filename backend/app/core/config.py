import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[3] / ".env")

APP_ENV = os.getenv("APP_ENV", "development")
MONGO_URL = os.getenv("MONGO_URL", "")
MONGO_DB = os.getenv("MONGO_DB", "careerpilot")
SQLITE_PATH = os.getenv("SQLITE_PATH", "careerpilot.db")
DEMO_ENABLED = os.getenv("DEMO_ENABLED", "true").lower() == "true"
SECURE_COOKIE = APP_ENV == "production"
JWT_SECRET = os.getenv("JWT_SECRET", "")
if SECURE_COOKIE and (len(JWT_SECRET) < 32 or not MONGO_URL):
    raise RuntimeError(
        "Production requires MongoDB and a JWT_SECRET of at least 32 characters"
    )
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
ADZUNA_APP_ID = os.getenv("ADZUNA_APP_ID", "")
ADZUNA_APP_KEY = os.getenv("ADZUNA_APP_KEY", "")
ADZUNA_COUNTRY = os.getenv("ADZUNA_COUNTRY", "in")
ORIGINS = (
    os.getenv("WEB_ORIGINS")
    or os.getenv("RENDER_EXTERNAL_URL")
    or "http://localhost:5173,http://127.0.0.1:5173"
).split(",")
