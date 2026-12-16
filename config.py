import os
from dotenv import load_dotenv

load_dotenv()

API_ID = int(os.getenv("API_ID", "0"))
API_HASH = os.getenv("API_HASH", "")
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
OWNER_ID = int(os.getenv("OWNER_ID", "0"))

START_IMG = os.getenv("START_IMG", "")  # image URL ya file_id (khali = sirf text)
SUPPORT_LINK = os.getenv("SUPPORT_LINK", "https://t.me/telegram")
UPDATE_LINK = os.getenv("UPDATE_LINK", "https://t.me/telegram")
OWNER_LINK = os.getenv("OWNER_LINK", "https://t.me/telegram")
DEVELOPER_LINK = os.getenv("DEVELOPER_LINK", "https://t.me/telegram")

# SESSION_1 ... SESSION_5 (Pyrogram string sessions)
SESSIONS = [
    s.strip()
    for s in (os.getenv(f"SESSION_{i}", "") for i in range(1, 6))
    if s.strip()
]

# ---- Keep-alive (Render sleep se bachane ke liye) ----
PORT = int(os.getenv("PORT", "8080"))
# Render apne aap RENDER_EXTERNAL_URL deta hai; chaho to PING_URL se override karo
PING_URL = os.getenv("PING_URL") or os.getenv("RENDER_EXTERNAL_URL", "")
PING_INTERVAL = int(os.getenv("PING_INTERVAL", "600"))  # seconds (10 min)

# autotrigger watcher kitne second mein VC check kare
WATCH_INTERVAL = int(os.getenv("WATCH_INTERVAL", "5"))
