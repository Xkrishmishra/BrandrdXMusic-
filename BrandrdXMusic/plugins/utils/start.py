"""
🚀 Start & Help Plugin
"""
import time

from pyrogram import Client, filters
from pyrogram.types import Message, CallbackQuery

from BrandrdXMusic import app
from BrandrdXMusic.utils.keyboards import start_buttons, help_back_button
from BrandrdXMusic.database import add_user, add_group
from config import BOT_NAME, BOT_USERNAME, SUPPORT_CHAT, IMAGE_FILL, OWNER_ID

START_TIME = time.time()

START_TEXT = """
🎵 **{bot_name}** — Your Ultimate Music & Group Manager!

Hey {name}! 👋 I'm a powerful Telegram bot packed with:

🎶 **Music Features**
  • Play music in voice chats via YouTube
  • Queue system with loop & skip
  • Inline controls — pause, resume, stop

👮 **Group Management**
  • Ban, mute, kick & warn system
  • Anti-spam & flood protection
  • Auto link filter & content moderation

📊 **Analytics**
  • Group stats & activity tracking
  • Top active users leaderboard

Use the buttons below to explore all features!
"""

MUSIC_HELP = """
🎵 **Music Commands**

`/play <song/url>` — Play music in voice chat
`/pause` — Pause current track
`/resume` — Resume paused track
`/skip` — Skip to next in queue
`/stop` — Stop and clear queue
`/queue` — Show current queue
`/current` — Show now playing
`/playlist <url>` — Add YouTube playlist

🎛 **Inline Controls**
Use the ⏸▶️⏭⏹ buttons below each now-playing message.
"""

ADMIN_HELP = """
👮 **Admin Commands**

**Moderation:**
`/ban <reply/ID> [reason]` — Ban a user
`/unban <reply/ID>` — Unban a user
`/mute <reply/ID> [time]` — Mute a user
`/unmute <reply/ID>` — Unmute a user
`/kick <reply/ID>` — Kick a user

**Warnings:**
`/warn <reply/ID> [reason]` — Warn a user
`/unwarn <reply/ID>` — Remove last warning
`/warns <reply/ID>` — Show user warnings
`/resetwarns <reply/ID>` — Reset all warnings

**Filters:**
`/filter <keyword> <reply>` — Add message filter
`/filters` — List all filters
`/stop <keyword>` — Remove a filter

**Links:**
`/antilink on/off` — Toggle link filter
"""

STATS_HELP = """
📊 **Stats & Info Commands**

`/stats` — Group analytics overview
`/top` — Most active users
`/id` — Get your/user/chat ID
`/info <reply/ID>` — Detailed user info
`/alive` — Check bot status
`/ping` — Bot response speed
`/uptime` — How long the bot has been running
"""


@app.on_message(filters.command("start"))
async def start_command(client: Client, message: Message):
    user = message.from_user

    # Save user to DB
    await add_user(user.id, {
        "first_name": user.first_name,
        "username": user.username,
    })

    # Save group if in group
    if message.chat.type.name in ("GROUP", "SUPERGROUP"):
        await add_group(message.chat.id, {"title": message.chat.title})

    text = START_TEXT.format(
        bot_name=BOT_NAME,
        name=user.first_name,
    )

    try:
        await message.reply_photo(
            photo=IMAGE_FILL,
            caption=text,
            reply_markup=start_buttons(BOT_USERNAME),
        )
    except Exception:
        await message.reply_text(
            text,
            reply_markup=start_buttons(BOT_USERNAME),
        )


@app.on_message(filters.command("help"))
async def help_command(client: Client, message: Message):
    await message.reply_text(
        "📖 **Help Menu** — Choose a category:",
        reply_markup=start_buttons(BOT_USERNAME),
    )


# ── Callback query handlers for help ─────────────────────────────────────────

@app.on_callback_query(filters.regex("^help_main$"))
async def help_main_cb(client: Client, query: CallbackQuery):
    await query.message.edit_text(
        "📖 **Help Menu** — Choose a category:",
        reply_markup=start_buttons(BOT_USERNAME),
    )


@app.on_callback_query(filters.regex("^help_music$"))
async def help_music_cb(client: Client, query: CallbackQuery):
    await query.message.edit_text(
        MUSIC_HELP,
        reply_markup=help_back_button(),
    )


@app.on_callback_query(filters.regex("^help_admin$"))
async def help_admin_cb(client: Client, query: CallbackQuery):
    await query.message.edit_text(
        ADMIN_HELP,
        reply_markup=help_back_button(),
    )


@app.on_callback_query(filters.regex("^help_stats$"))
async def help_stats_cb(client: Client, query: CallbackQuery):
    await query.message.edit_text(
        STATS_HELP,
        reply_markup=help_back_button(),
    )


@app.on_callback_query(filters.regex("^help_settings$"))
async def help_settings_cb(client: Client, query: CallbackQuery):
    await query.message.edit_text(
        "⚙️ **Settings** — Coming soon!\n\nUse admin commands to configure the bot.",
        reply_markup=help_back_button(),
    )


# ── /alive ────────────────────────────────────────────────────────────────────

@app.on_message(filters.command("alive"))
async def alive_command(client: Client, message: Message):
    uptime = int(time.time() - START_TIME)
    h, remainder = divmod(uptime, 3600)
    m, s = divmod(remainder, 60)
    me = await client.get_me()
    await message.reply_text(
        f"✅ **{BOT_NAME} is alive!**\n\n"
        f"🤖 **Bot:** @{me.username}\n"
        f"⏱ **Uptime:** `{h}h {m}m {s}s`\n"
        f"👑 **Owner:** `{OWNER_ID}`\n"
        f"🐍 **Framework:** Pyrogram + PyTgCalls"
    )


# ── /ping ─────────────────────────────────────────────────────────────────────

@app.on_message(filters.command("ping"))
async def ping_command(client: Client, message: Message):
    start = time.time()
    sent = await message.reply_text("🏓 Pong!")
    delta = round((time.time() - start) * 1000, 2)
    await sent.edit_text(f"🏓 **Pong!**\n⚡ `{delta}ms`")


# ── /uptime ───────────────────────────────────────────────────────────────────

@app.on_message(filters.command("uptime"))
async def uptime_command(client: Client, message: Message):
    uptime = int(time.time() - START_TIME)
    h, r = divmod(uptime, 3600)
    m, s = divmod(r, 60)
    await message.reply_text(
        f"⏱ **Uptime:** `{h}h {m}m {s}s`"
    )
