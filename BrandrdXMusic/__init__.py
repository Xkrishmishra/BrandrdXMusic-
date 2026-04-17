import logging
import os
import sys
from pyrogram import Client
from config import (
    API_ID,
    API_HASH,
    BOT_TOKEN,
    MONGO_DB_URI,
    LOG_GROUP_ID,
    OWNER_ID,
    SUDO_USERS,
)

# ── Logger ────────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("logs/bot.log"),
    ],
)
LOGGER = logging.getLogger("BrandrdXMusic")

# ── Pyrogram Client ───────────────────────────────────────────────────────────
app = Client(
    name="BrandrdXMusic",
    api_id=API_ID,
    api_hash=API_HASH,
    bot_token=BOT_TOKEN,
    plugins=dict(root="BrandrdXMusic/plugins"),
    sleep_threshold=10,
)

LOGGER.info("BrandrdXMusic initializing…")
