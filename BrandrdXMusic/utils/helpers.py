"""
Shared utilities: decorators, permission checks, formatting helpers.
"""
import time
from functools import wraps
from typing import Callable

from pyrogram import filters
from pyrogram.types import Message, ChatMember
from pyrogram.enums import ChatMemberStatus, ChatType

from config import OWNER_ID, SUDO_USERS, FLOOD_WAIT
from BrandrdXMusic import LOGGER


# ── Permission helpers ────────────────────────────────────────────────────────

def is_owner(user_id: int) -> bool:
    return user_id == OWNER_ID


def is_sudo(user_id: int) -> bool:
    return user_id in SUDO_USERS or is_owner(user_id)


async def is_admin(client, chat_id: int, user_id: int) -> bool:
    if is_sudo(user_id):
        return True
    try:
        member: ChatMember = await client.get_chat_member(chat_id, user_id)
        return member.status in (
            ChatMemberStatus.ADMINISTRATOR,
            ChatMemberStatus.OWNER,
        )
    except Exception:
        return False


# ── Flood control storage ─────────────────────────────────────────────────────

_flood_cache: dict[int, float] = {}


def is_flooded(user_id: int) -> bool:
    now = time.time()
    last = _flood_cache.get(user_id, 0)
    if now - last < FLOOD_WAIT:
        return True
    _flood_cache[user_id] = now
    return False


# ── Decorators ────────────────────────────────────────────────────────────────

def owner_only(func: Callable):
    """Allow only the bot owner."""
    @wraps(func)
    async def wrapper(client, message: Message, *args, **kwargs):
        if not is_owner(message.from_user.id):
            await message.reply_text("⛔ **Owner only command.**")
            return
        return await func(client, message, *args, **kwargs)
    return wrapper


def sudo_only(func: Callable):
    """Allow owner + sudo users."""
    @wraps(func)
    async def wrapper(client, message: Message, *args, **kwargs):
        if not is_sudo(message.from_user.id):
            await message.reply_text("⛔ **Sudo only command.**")
            return
        return await func(client, message, *args, **kwargs)
    return wrapper


def admin_only(func: Callable):
    """Allow admins/owner/sudo in groups."""
    @wraps(func)
    async def wrapper(client, message: Message, *args, **kwargs):
        if message.chat.type == ChatType.PRIVATE:
            return await func(client, message, *args, **kwargs)
        if not await is_admin(client, message.chat.id, message.from_user.id):
            await message.reply_text("⛔ **Admin only command.**")
            return
        return await func(client, message, *args, **kwargs)
    return wrapper


def flood_control(func: Callable):
    """Basic per-user flood control."""
    @wraps(func)
    async def wrapper(client, message: Message, *args, **kwargs):
        if is_flooded(message.from_user.id):
            return  # silently ignore
        return await func(client, message, *args, **kwargs)
    return wrapper


# ── Formatting helpers ────────────────────────────────────────────────────────

def time_to_seconds(duration: str) -> int:
    """'H:MM:SS' or 'M:SS' → seconds."""
    parts = duration.split(":")
    parts = [int(p) for p in parts]
    if len(parts) == 3:
        return parts[0] * 3600 + parts[1] * 60 + parts[2]
    elif len(parts) == 2:
        return parts[0] * 60 + parts[1]
    return int(parts[0])


def seconds_to_min(seconds: int) -> str:
    """Seconds → 'M:SS'."""
    m, s = divmod(seconds, 60)
    h, m = divmod(m, 60)
    if h:
        return f"{h}:{m:02}:{s:02}"
    return f"{m}:{s:02}"


def humanbytes(size: int) -> str:
    if not size:
        return "0 B"
    power = 2 ** 10
    n = 0
    units = {0: "B", 1: "KB", 2: "MB", 3: "GB", 4: "TB"}
    while size > power:
        size /= power
        n += 1
    return f"{round(size, 2)} {units[n]}"


def get_readable_time(seconds: int) -> str:
    periods = [("d", 86400), ("h", 3600), ("m", 60), ("s", 1)]
    result = ""
    for name, count in periods:
        if seconds >= count:
            val, seconds = divmod(seconds, count)
            result += f"{val}{name} "
    return result.strip() or "0s"
