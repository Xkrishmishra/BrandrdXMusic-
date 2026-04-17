import os
from dotenv import load_dotenv

load_dotenv()

# ── Core ──────────────────────────────────────────────────────────────────────
API_ID: int = int(os.getenv("API_ID", 0))
API_HASH: str = os.getenv("API_HASH", "")
BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")

# ── Database ──────────────────────────────────────────────────────────────────
MONGO_DB_URI: str = os.getenv("MONGO_DB_URI", "")

# ── Owner & Sudo ──────────────────────────────────────────────────────────────
OWNER_ID: int = int(os.getenv("OWNER_ID", 0))

_sudo_raw = os.getenv("SUDO_USERS", "")
SUDO_USERS: list[int] = [int(x) for x in _sudo_raw.split() if x.isdigit()]

# ── Logging ───────────────────────────────────────────────────────────────────
LOG_GROUP_ID: int = int(os.getenv("LOG_GROUP_ID", 0))

# ── Bot Branding ──────────────────────────────────────────────────────────────
BOT_NAME: str = os.getenv("BOT_NAME", "BrandrdXMusic")
BOT_USERNAME: str = os.getenv("BOT_USERNAME", "BrandrdXMusicBot")
SUPPORT_CHAT: str = os.getenv("SUPPORT_CHAT", "")
IMAGE_FILL: str = os.getenv(
    "IMAGE_FILL",
    "https://te.legra.ph/file/your-banner.jpg",  # replace in .env
)

# ── Music ─────────────────────────────────────────────────────────────────────
DURATION_LIMIT: int = int(os.getenv("DURATION_LIMIT", 120))   # minutes
PLAYLIST_LIMIT: int = int(os.getenv("PLAYLIST_LIMIT", 15))

# ── Anti-Spam ─────────────────────────────────────────────────────────────────
WARN_LIMIT: int = int(os.getenv("WARN_LIMIT", 3))
FLOOD_WAIT: int = int(os.getenv("FLOOD_WAIT", 5))            # seconds

# ── Content Filter ────────────────────────────────────────────────────────────
BLOCKED_WORDS: list[str] = [
    w for w in os.getenv("BLOCKED_WORDS", "").split(",") if w
]
