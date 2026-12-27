"""All settings in one place. Values come from .env."""
import os

from dotenv import load_dotenv

load_dotenv()

# Vercel's filesystem is read-only except for /tmp, and Vercel sets VERCEL=1.
_DEFAULT_DB = "/tmp/dhaba.db" if os.getenv("VERCEL") else "dhaba.db"

DB_PATH: str = os.getenv("DB_PATH", _DEFAULT_DB)
LOG_FILE: str = os.getenv("LOG_FILE", "dhaba.log")
WEATHER_URL: str = os.getenv(
    "WEATHER_URL", "https://api.open-meteo.com/v1/forecast"
)
STOVES: int = int(os.getenv("STOVES", "2"))
PAYMENT_TIMEOUT: float = float(os.getenv("PAYMENT_TIMEOUT", "2"))
