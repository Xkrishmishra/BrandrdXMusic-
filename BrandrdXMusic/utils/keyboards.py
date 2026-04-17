"""Reusable inline keyboard builders."""
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def music_controls(chat_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("⏸ Pause", callback_data=f"music_pause_{chat_id}"),
            InlineKeyboardButton("▶️ Resume", callback_data=f"music_resume_{chat_id}"),
        ],
        [
            InlineKeyboardButton("⏭ Skip", callback_data=f"music_skip_{chat_id}"),
            InlineKeyboardButton("⏹ Stop", callback_data=f"music_stop_{chat_id}"),
        ],
        [
            InlineKeyboardButton("📋 Queue", callback_data=f"music_queue_{chat_id}"),
            InlineKeyboardButton("🔁 Loop", callback_data=f"music_loop_{chat_id}"),
        ],
    ])


def start_buttons(bot_username: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("➕ Add to Group", url=f"https://t.me/{bot_username}?startgroup=true"),
            InlineKeyboardButton("📖 Help", callback_data="help_main"),
        ],
        [
            InlineKeyboardButton("🎵 Music Help", callback_data="help_music"),
            InlineKeyboardButton("👮 Admin Help", callback_data="help_admin"),
        ],
        [
            InlineKeyboardButton("📊 Stats", callback_data="help_stats"),
            InlineKeyboardButton("⚙️ Settings", callback_data="help_settings"),
        ],
    ])


def help_back_button() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("🏠 Back", callback_data="help_main"),
    ]])


def confirm_action(action: str, target_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("✅ Confirm", callback_data=f"confirm_{action}_{target_id}"),
        InlineKeyboardButton("❌ Cancel", callback_data="cancel_action"),
    ]])
