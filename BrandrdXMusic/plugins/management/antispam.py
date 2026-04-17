"""
🛡️ Anti-Spam & Auto-Moderation Plugin
- Flood control
- Link filter (antilink)
- Blocked word filter
- NSFW keyword filter
- Auto-warn on violations
"""
import re
import time
from collections import defaultdict

from pyrogram import Client, filters
from pyrogram.types import Message, ChatPermissions
from pyrogram.enums import ChatType

from BrandrdXMusic import app, LOGGER
from BrandrdXMusic.utils.helpers import is_sudo, is_admin
from BrandrdXMusic.database import add_warn, reset_warns, get_filter
from config import WARN_LIMIT, BLOCKED_WORDS, LOG_GROUP_ID

# ── Per-group antilink state (in-memory; persist via DB for production) ───────
_antilink_groups: set[int] = set()

# ── Flood tracking ─────────────────────────────────────────────────────────────
_flood_track: dict[tuple, list] = defaultdict(list)
FLOOD_COUNT = 5        # messages
FLOOD_WINDOW = 5       # seconds

# ── URL regex ─────────────────────────────────────────────────────────────────
URL_PATTERN = re.compile(
    r"(https?://[^\s]+|t\.me/[^\s]+|@[a-zA-Z0-9_]{5,})",
    re.IGNORECASE,
)

# ── NSFW keywords (extend as needed) ─────────────────────────────────────────
NSFW_WORDS = {
    "porn", "xxx", "nsfw", "nude", "naked",
    "sex", "adult", "onlyfans", "escort",
}


def has_url(text: str) -> bool:
    if not text:
        return False
    return bool(URL_PATTERN.search(text))


def has_blocked_word(text: str) -> bool:
    if not text:
        return False
    t = text.lower()
    return any(w in t for w in BLOCKED_WORDS)


def has_nsfw(text: str) -> bool:
    if not text:
        return False
    t = text.lower().split()
    return any(w in NSFW_WORDS for w in t)


def is_flooding(chat_id: int, user_id: int) -> bool:
    key = (chat_id, user_id)
    now = time.time()
    _flood_track[key] = [t for t in _flood_track[key] if now - t < FLOOD_WINDOW]
    _flood_track[key].append(now)
    return len(_flood_track[key]) >= FLOOD_COUNT


# ── /antilink ─────────────────────────────────────────────────────────────────

@app.on_message(filters.command("antilink") & filters.group)
async def antilink_command(client: Client, message: Message):
    if not await is_admin(client, message.chat.id, message.from_user.id):
        await message.reply_text("⛔ Admin only.")
        return
    args = message.command
    if len(args) < 2 or args[1].lower() not in ("on", "off"):
        await message.reply_text("ℹ️ Usage: `/antilink on` or `/antilink off`")
        return
    if args[1].lower() == "on":
        _antilink_groups.add(message.chat.id)
        await message.reply_text("🔗 **Anti-link enabled.** Links will be deleted and users warned.")
    else:
        _antilink_groups.discard(message.chat.id)
        await message.reply_text("🔗 **Anti-link disabled.**")


# ── Main message handler ──────────────────────────────────────────────────────

@app.on_message(
    filters.group
    & ~filters.service
    & filters.text
    & ~filters.command([
        "play", "pause", "resume", "skip", "stop", "queue", "current",
        "ban", "unban", "mute", "unmute", "kick", "warn", "warns",
        "resetwarns", "antilink", "filter", "filters", "stats", "top",
        "id", "info", "alive", "ping", "uptime", "start", "help",
    ]),
    group=1,
)
async def auto_mod_handler(client: Client, message: Message):
    """Auto moderation: flood, links, blocked words, NSFW."""
    chat_id = message.chat.id
    user = message.from_user
    if not user:
        return
    if is_sudo(user.id):
        return
    if await is_admin(client, chat_id, user.id):
        return

    text = message.text or message.caption or ""
    violation = None

    # 1. Flood check
    if is_flooding(chat_id, user.id):
        violation = "flood"

    # 2. Anti-link
    elif chat_id in _antilink_groups and has_url(text):
        violation = "link"

    # 3. Blocked words
    elif has_blocked_word(text):
        violation = "blocked_word"

    # 4. NSFW
    elif has_nsfw(text):
        violation = "nsfw"

    if not violation:
        return

    # Delete the offending message
    try:
        await message.delete()
    except Exception:
        pass

    # Auto-warn
    try:
        warn_count = await add_warn(chat_id, user.id, violation)
        violation_labels = {
            "flood": "⚡ Sending too fast (flood)",
            "link": "🔗 Sending links (anti-link)",
            "blocked_word": "🤬 Using blocked words",
            "nsfw": "🔞 Sending NSFW content",
        }
        label = violation_labels.get(violation, violation)

        if warn_count >= WARN_LIMIT:
            await client.ban_chat_member(chat_id, user.id)
            await reset_warns(chat_id, user.id)
            warn_msg = await message.chat.send_message(
                f"🚫 **Auto-banned** [{user.first_name}](tg://user?id={user.id})\n"
                f"**Reason:** {label}\n"
                f"Reached {WARN_LIMIT}/{WARN_LIMIT} warnings."
            )
        else:
            warn_msg = await message.chat.send_message(
                f"⚠️ [{user.first_name}](tg://user?id={user.id}) **warned!**\n"
                f"**Reason:** {label}\n"
                f"**Warns:** `{warn_count}/{WARN_LIMIT}`"
            )

        # Auto-delete warning after 15s
        import asyncio
        await asyncio.sleep(15)
        try:
            await warn_msg.delete()
        except Exception:
            pass

    except Exception as e:
        LOGGER.error(f"Auto-mod error: {e}")


# ── Custom filter system ──────────────────────────────────────────────────────

@app.on_message(
    filters.group & ~filters.service & filters.text,
    group=2,
)
async def custom_filter_handler(client: Client, message: Message):
    """Check if message matches any custom filter keyword."""
    text = message.text or message.caption
    if not text:
        return
    words = text.lower().split()
    for word in words:
        reply = await get_filter(message.chat.id, word)
        if reply:
            await message.reply_text(reply)
            break
