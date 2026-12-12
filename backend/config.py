import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me")
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite+aiosqlite:///{DATA_DIR / 'favourite.db'}")
PORT = int(os.getenv("PORT", "8000"))

ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@favourite.local")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
WEBAPP_URL = os.getenv("WEBAPP_URL", "http://localhost:8000")
TELEGRAM_BOT_USERNAME = os.getenv("TELEGRAM_BOT_USERNAME", "")

VK_APP_ID = os.getenv("VK_APP_ID", "")
VK_APP_SECRET = os.getenv("VK_APP_SECRET", "")
VK_REDIRECT_URI = os.getenv("VK_REDIRECT_URI", f"{WEBAPP_URL}/api/auth/vk/callback")

SMSRU_API_ID = os.getenv("SMSRU_API_ID", "")

SITE_NAME = os.getenv("SITE_NAME", "Favourite FC")
ALLOWED_ORIGINS = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "*").split(",") if o.strip()]

JWT_ALGORITHM = "HS256"
JWT_EXPIRE_HOURS = 72
OTP_EXPIRE_MINUTES = 10
