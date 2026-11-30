import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_IDS_RAW = os.getenv("ADMIN_IDS", "")
ADMIN_IDS = [int(x.strip()) for x in ADMIN_IDS_RAW.split(",") if x.strip().isdigit()]
# Railway volume /data ga mount qilinadi, local uchun data/ papkasi
_default_db = "/data/competition_pro.db" if os.path.exists("/data") else "data/competition_pro.db"
DATABASE_PATH = os.getenv("DATABASE_PATH", _default_db)
TIMEZONE = os.getenv("TIMEZONE", "Asia/Tashkent")

# Sport turlari
SPORT_TYPES = {
    "football": "⚽ Futbol",
    "tennis": "🎾 Tennis",
    "chess": "♟️ Shaxmat",
    "basketball": "🏀 Basketbol",
    "volleyball": "🏐 Voleybol",
    "boxing": "🥊 Boks",
    "wrestling": "🤼 Kurash",
    "athletics": "🏃 Atletika",
    "swimming": "🏊 Suzish",
    "table_tennis": "🏓 Stol tennisi",
    "other": "🏅 Boshqa",
}

# Reyting ballari
RATING_POINTS = {
    "win": 10,
    "draw": 5,
    "loss": 0,
    "participation": 2,
}

# Musobaqa holatlari
COMPETITION_STATUS = {
    "upcoming": "🟡 Kutilmoqda",
    "registration": "🟢 Ro'yxatdan o'tish ochiq",
    "ongoing": "🔵 Davom etmoqda",
    "finished": "⚫ Tugagan",
    "cancelled": "🔴 Bekor qilingan",
}
