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
