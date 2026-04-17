"""
🎵 Music Plugin — /play /pause /resume /skip /stop /queue /current
"""
import asyncio

from pyrogram import Client, filters
from pyrogram.types import Message, CallbackQuery
from pyrogram.enums import ChatType

from BrandrdXMusic import app, LOGGER
from BrandrdXMusic.core.call import (
    Track, get_queue, add_to_queue,
    pause_stream, resume_stream, skip_stream, stop_stream,
)
from BrandrdXMusic.utils.youtube import YouTubeAPI
from BrandrdXMusic.utils.keyboards import music_controls
from BrandrdXMusic.utils.helpers import flood_control, seconds_to_min
from BrandrdXMusic.database import add_user, increment_activity
from config import DURATION_LIMIT, BOT_NAME, OWNER_ID, SUDO_USERS

ytapi = YouTubeAPI()

# ── /play ─────────────────────────────────────────────────────────────────────

@app.on_message(filters.command(["play", "p"]) & filters.group)
@flood_control
async def play_command(client: Client, message: Message):
    chat_id = message.chat.id
    user = message.from_user

    query = " ".join(message.command[1:])
    url = await ytapi.url(message)

    if not query and not url:
        await message.reply_text(
            "🎵 **Usage:** `/play <song name or YouTube URL>`\n\n"
            "**Examples:**\n"
            "• `/play Blinding Lights`\n"
            "• `/play https://youtube.com/watch?v=...`"
        )
        return

    status_msg = await message.reply_text("🔍 **Searching…**")

    try:
        if url and await ytapi.exists(url):
            search_query = url
        else:
            search_query = query or url

        track_info, vidid = await ytapi.track(search_query)

        # Duration guard
        dur_sec = 0
        if track_info.get("duration_min"):
            from BrandrdXMusic.utils.helpers import time_to_seconds
            dur_sec = time_to_seconds(track_info["duration_min"])
        if dur_sec > DURATION_LIMIT * 60:
            await status_msg.edit_text(
                f"⏰ **Track too long!**\nMax duration: `{DURATION_LIMIT} minutes`"
            )
            return

        await status_msg.edit_text("⬇️ **Downloading…**")

        file_path, success = await ytapi.download(
            track_info["link"], status_msg
        )

        if not success or not file_path:
            await status_msg.edit_text("❌ **Download failed. Try again.**")
            return

        track = Track(
            title=track_info["title"],
            duration=track_info.get("duration_min", "Unknown"),
            duration_sec=dur_sec,
            thumb=track_info["thumb"],
            vidid=vidid,
            link=track_info["link"],
            file=file_path,
            requested_by=user.id,
            requested_name=user.first_name,
        )

        position = await add_to_queue(chat_id, track)

        if position == 1:
            caption = (
                f"🎵 **Now Playing**\n\n"
                f"**Title:** {track.title}\n"
                f"**Duration:** `{track.duration}`\n"
                f"**Requested by:** [{user.first_name}](tg://user?id={user.id})"
            )
        else:
            caption = (
                f"📋 **Added to Queue** (#{position - 1})\n\n"
                f"**Title:** {track.title}\n"
                f"**Duration:** `{track.duration}`\n"
                f"**Requested by:** [{user.first_name}](tg://user?id={user.id})"
            )

        await status_msg.delete()
        await message.reply_photo(
            photo=track.thumb,
            caption=caption,
            reply_markup=music_controls(chat_id),
        )

        # Track user activity
        await increment_activity(chat_id, user.id)
        await add_user(user.id, {
            "first_name": user.first_name,
            "username": user.username,
        })

    except RuntimeError as e:
        await status_msg.edit_text(f"❌ **Error:** `{e}`")
    except Exception as e:
        LOGGER.error(f"/play error: {e}", exc_info=True)
        await status_msg.edit_text(
            "❌ **Something went wrong.** Please try again."
        )


# ── /pause ────────────────────────────────────────────────────────────────────

@app.on_message(filters.command("pause") & filters.group)
async def pause_command(client: Client, message: Message):
    chat_id = message.chat.id
    state = get_queue(chat_id)
    if not state.current:
        await message.reply_text("❌ **Nothing is playing.**")
        return
    if state.paused:
        await message.reply_text("⚠️ **Already paused.**")
        return
    try:
        await pause_stream(chat_id)
        await message.reply_text(
            f"⏸ **Paused:** `{state.current.title}`\n"
            f"Use /resume to continue.",
            reply_markup=music_controls(chat_id),
        )
    except Exception as e:
        await message.reply_text(f"❌ Error: `{e}`")


# ── /resume ───────────────────────────────────────────────────────────────────

@app.on_message(filters.command("resume") & filters.group)
async def resume_command(client: Client, message: Message):
    chat_id = message.chat.id
    state = get_queue(chat_id)
    if not state.paused:
        await message.reply_text("⚠️ **Not paused.**")
        return
    try:
        await resume_stream(chat_id)
        await message.reply_text(
            f"▶️ **Resumed:** `{state.current.title}`",
            reply_markup=music_controls(chat_id),
        )
    except Exception as e:
        await message.reply_text(f"❌ Error: `{e}`")


# ── /skip ─────────────────────────────────────────────────────────────────────

@app.on_message(filters.command("skip") & filters.group)
async def skip_command(client: Client, message: Message):
    chat_id = message.chat.id
    state = get_queue(chat_id)
    if not state.current:
        await message.reply_text("❌ **Nothing is playing.**")
        return
    skipped = state.current
    try:
        nxt = await skip_stream(chat_id)
        if nxt:
            await message.reply_text(
                f"⏭ **Skipped:** `{skipped.title}`\n"
                f"🎵 **Now Playing:** `{nxt.title}`",
                reply_markup=music_controls(chat_id),
            )
        else:
            await message.reply_text(
                f"⏭ **Skipped:** `{skipped.title}`\n"
                "📋 Queue is now empty."
            )
    except Exception as e:
        await message.reply_text(f"❌ Error: `{e}`")


# ── /stop ─────────────────────────────────────────────────────────────────────

@app.on_message(filters.command("stop") & filters.group)
async def stop_command(client: Client, message: Message):
    chat_id = message.chat.id
    try:
        await stop_stream(chat_id)
        await message.reply_text("⏹ **Stopped.** Queue cleared and left voice chat.")
    except Exception as e:
        await message.reply_text(f"❌ Error: `{e}`")


# ── /queue ────────────────────────────────────────────────────────────────────

@app.on_message(filters.command(["queue", "q"]) & filters.group)
async def queue_command(client: Client, message: Message):
    chat_id = message.chat.id
    state = get_queue(chat_id)

    if not state.current and not state.tracks:
        await message.reply_text("📋 **Queue is empty.**")
        return

    lines = []
    if state.current:
        status = "⏸ (paused)" if state.paused else "🎵 (playing)"
        lines.append(
            f"**Now Playing {status}:**\n"
            f"  `{state.current.title}` — `{state.current.duration}`\n"
            f"  👤 {state.current.requested_name}\n"
        )

    if state.tracks:
        lines.append("**Up Next:**")
        for i, t in enumerate(state.tracks, 1):
            lines.append(f"  `{i}.` {t.title} — `{t.duration}` (👤 {t.requested_name})")

    await message.reply_text("\n".join(lines), reply_markup=music_controls(chat_id))


# ── /current ──────────────────────────────────────────────────────────────────

@app.on_message(filters.command("current") & filters.group)
async def current_command(client: Client, message: Message):
    chat_id = message.chat.id
    state = get_queue(chat_id)
    if not state.current:
        await message.reply_text("❌ **Nothing is currently playing.**")
        return
    t = state.current
    status = "⏸ Paused" if state.paused else "▶️ Playing"
    await message.reply_photo(
        photo=t.thumb,
        caption=(
            f"🎵 **Current Track**\n\n"
            f"**Status:** {status}\n"
            f"**Title:** {t.title}\n"
            f"**Duration:** `{t.duration}`\n"
            f"**Requested by:** [{t.requested_name}](tg://user?id={t.requested_by})\n"
            f"**Loop:** {'✅' if state.loop else '❌'}\n"
            f"**Queue Length:** {len(state.tracks)} tracks"
        ),
        reply_markup=music_controls(chat_id),
    )


# ── Inline button callbacks ───────────────────────────────────────────────────

@app.on_callback_query(filters.regex(r"^music_(pause|resume|skip|stop|queue|loop)_(-?\d+)$"))
async def music_callback(client: Client, query: CallbackQuery):
    action = query.matches[0].group(1)
    chat_id = int(query.matches[0].group(2))
    user = query.from_user
    state = get_queue(chat_id)

    # Verify user is in that chat
    try:
        member = await client.get_chat_member(chat_id, user.id)
    except Exception:
        await query.answer("⛔ You're not in that group.", show_alert=True)
        return

    if action == "pause":
        if state.paused:
            await query.answer("Already paused!", show_alert=True)
            return
        await pause_stream(chat_id)
        await query.answer("⏸ Paused!")
        await query.message.edit_caption(
            caption=query.message.caption + "\n\n⏸ **Paused**",
            reply_markup=music_controls(chat_id),
        )

    elif action == "resume":
        if not state.paused:
            await query.answer("Not paused!", show_alert=True)
            return
        await resume_stream(chat_id)
        await query.answer("▶️ Resumed!")

    elif action == "skip":
        if not state.current:
            await query.answer("Nothing playing!", show_alert=True)
            return
        await skip_stream(chat_id)
        await query.answer("⏭ Skipped!")
        await query.message.delete()

    elif action == "stop":
        await stop_stream(chat_id)
        await query.answer("⏹ Stopped!")
        await query.message.delete()

    elif action == "queue":
        if not state.tracks:
            await query.answer("Queue is empty!", show_alert=True)
            return
        q_text = "\n".join(
            [f"{i}. {t.title}" for i, t in enumerate(state.tracks[:5], 1)]
        )
        if len(state.tracks) > 5:
            q_text += f"\n…and {len(state.tracks) - 5} more"
        await query.answer(q_text, show_alert=True)

    elif action == "loop":
        state.loop = not state.loop
        await query.answer(f"🔁 Loop {'enabled' if state.loop else 'disabled'}!")
