import os
from zoneinfo import ZoneInfo

def _req(k):
    v = os.getenv(k)
    if not v: raise RuntimeError(f"{k} environment variable o'rnatilmagan")
    return v

BOT_TOKEN = _req("BOT_TOKEN")
ALLOWED_USER_IDS = {int(x) for x in os.getenv("ALLOWED_USER_IDS", "").split(",") if x.strip()}
WEBHOOK_SECRET = _req("WEBHOOK_SECRET")
PUBLIC_URL = os.getenv("PUBLIC_URL", "").rstrip("/")
GOOGLE_CLIENT_ID = _req("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = _req("GOOGLE_CLIENT_SECRET")
GOOGLE_REFRESH_TOKEN = _req("GOOGLE_REFRESH_TOKEN")
DRIVE_FOLDER_ID = _req("DRIVE_FOLDER_ID")
ACCESS_KEY = _req("ACCESS_KEY")
ALLOWED_ORIGINS = [o.strip().rstrip("/") for o in os.getenv("ALLOWED_ORIGINS", "").split(",") if o.strip()]
TZ = ZoneInfo("Asia/Tashkent")
DISEASES = ["ORVI", "Gripp", "Pnevmoniya", "Bronxit", "COVID-19", "Boshqa"]
MAX_BYTES = 20 * 1024 * 1024  # Telegram bot yuklab olish chegarasi
