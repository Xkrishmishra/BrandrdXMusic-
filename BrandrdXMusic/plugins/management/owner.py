"""
🔐 Owner & Sudo Commands Plugin
Commands: /broadcast /addsudo /delsudo /sudolist /gban /ungban /restart
"""
import asyncio
import os
import sys

from pyrogram import Client, filters
from pyrogram.types import Message

from BrandrdXMusic import app, LOGGER
from BrandrdXMusic.utils.helpers import owner_only, sudo_only, is_sudo
from BrandrdXMusic.database import get_all_users, get_all_groups
from config import OWNER_ID, SUDO_USERS, BOT_NAME, LOG_GROUP_ID

# In-memory gban list (extend to DB for persistence)
_gbanned: set[int] = set()


# ── /broadcast ────────────────────────────────────────────────────────────────

@app.on_message(filters.command("broadcast") & filters.private)
@sudo_only
async def broadcast_command(client: Client, message: Message):
    if not message.reply_to_message:
        await message.reply_text("❌ **Reply to a message to broadcast.**")
        return

    status = await message.reply_text("📢 **Broadcasting…**")
    users = await get_all_users()
    ok = fail = 0

    for user in users:
        try:
            await message.reply_to_message.copy(user["user_id"])
            ok += 1
        except Exception:
            fail += 1
        await asyncio.sleep(0.05)  # rate limit safety

    await status.edit_text(
        f"📢 **Broadcast Complete**\n\n"
        f"✅ Sent: `{ok}`\n"
        f"❌ Failed: `{fail}`"
    )


# ── /gcast (group broadcast) ──────────────────────────────────────────────────

@app.on_message(filters.command("gcast") & filters.private)
@sudo_only
async def gcast_command(client: Client, message: Message):
    if not message.reply_to_message:
        await message.reply_text("❌ **Reply to a message to broadcast to groups.**")
        return

    status = await message.reply_text("📢 **Group broadcasting…**")
    groups = await get_all_groups()
    ok = fail = 0

    for group in groups:
        try:
            await message.reply_to_message.copy(group["chat_id"])
            ok += 1
        except Exception:
            fail += 1
        await asyncio.sleep(0.1)

    await status.edit_text(
        f"📢 **Group Broadcast Complete**\n\n"
        f"✅ Sent: `{ok}`\n"
        f"❌ Failed: `{fail}`"
    )


# ── /addsudo / /delsudo ───────────────────────────────────────────────────────

@app.on_message(filters.command("addsudo"))
@owner_only
async def addsudo_command(client: Client, message: Message):
    args = message.command
    if len(args) < 2:
        await message.reply_text("❌ **Usage:** `/addsudo <user_id>`")
        return
    try:
        uid = int(args[1])
    except ValueError:
        await message.reply_text("❌ Provide a valid user ID.")
        return
    if uid not in SUDO_USERS:
        SUDO_USERS.append(uid)
    await message.reply_text(f"✅ **Added sudo:** `{uid}`")
    if LOG_GROUP_ID:
        try:
            await client.send_message(LOG_GROUP_ID, f"➕ Sudo added: `{uid}` by owner.")
        except Exception:
            pass


@app.on_message(filters.command("delsudo"))
@owner_only
async def delsudo_command(client: Client, message: Message):
    args = message.command
    if len(args) < 2:
        await message.reply_text("❌ **Usage:** `/delsudo <user_id>`")
        return
    try:
        uid = int(args[1])
    except ValueError:
        await message.reply_text("❌ Provide a valid user ID.")
        return
    if uid in SUDO_USERS:
        SUDO_USERS.remove(uid)
    await message.reply_text(f"✅ **Removed sudo:** `{uid}`")


@app.on_message(filters.command("sudolist"))
@sudo_only
async def sudolist_command(client: Client, message: Message):
    lines = [f"👑 **Owner:** `{OWNER_ID}`\n", "🛡️ **Sudo Users:**"]
    if SUDO_USERS:
        for uid in SUDO_USERS:
            try:
                u = await client.get_users(uid)
                lines.append(f"  • [{u.first_name}](tg://user?id={u.id}) — `{uid}`")
            except Exception:
                lines.append(f"  • `{uid}`")
    else:
        lines.append("  None")
    await message.reply_text("\n".join(lines))


# ── /gban / /ungban ───────────────────────────────────────────────────────────

@app.on_message(filters.command("gban"))
@sudo_only
async def gban_command(client: Client, message: Message):
    args = message.command
    target_id = None
    reason = "No reason"

    if message.reply_to_message:
        target_id = message.reply_to_message.from_user.id
        if len(args) > 1:
            reason = " ".join(args[1:])
    elif len(args) > 1:
        try:
            target_id = int(args[1])
            if len(args) > 2:
                reason = " ".join(args[2:])
        except ValueError:
            await message.reply_text("❌ Provide a valid user ID.")
            return

    if not target_id:
        await message.reply_text("❌ **Usage:** `/gban <reply/ID> [reason]`")
        return

    if is_sudo(target_id):
        await message.reply_text("⛔ Cannot gban a sudo user.")
        return

    _gbanned.add(target_id)
    await message.reply_text(
        f"🌐 **Global Banned:** `{target_id}`\n**Reason:** {reason}"
    )
    if LOG_GROUP_ID:
        try:
            await client.send_message(
                LOG_GROUP_ID,
                f"🌐 <b>GBAN</b>\n"
                f"<b>User:</b> <code>{target_id}</code>\n"
                f"<b>By:</b> {message.from_user.first_name}\n"
                f"<b>Reason:</b> {reason}",
            )
        except Exception:
            pass


@app.on_message(filters.command("ungban"))
@sudo_only
async def ungban_command(client: Client, message: Message):
    args = message.command
    if len(args) < 2:
        await message.reply_text("❌ **Usage:** `/ungban <user_id>`")
        return
    try:
        uid = int(args[1])
    except ValueError:
        await message.reply_text("❌ Provide a valid user ID.")
        return
    _gbanned.discard(uid)
    await message.reply_text(f"✅ **Global Unbanned:** `{uid}`")


# ── Gban enforcement ──────────────────────────────────────────────────────────

@app.on_message(filters.group & ~filters.service, group=0)
async def gban_check(client: Client, message: Message):
    if not message.from_user:
        return
    if message.from_user.id in _gbanned:
        try:
            await client.ban_chat_member(message.chat.id, message.from_user.id)
            await message.reply_text(
                f"🌐 **Global banned user detected and removed.**\n"
                f"`{message.from_user.id}`"
            )
        except Exception:
            pass


# ── /restart ──────────────────────────────────────────────────────────────────

@app.on_message(filters.command("restart"))
@owner_only
async def restart_command(client: Client, message: Message):
    await message.reply_text("🔄 **Restarting…**")
    LOGGER.info("Restart triggered by owner.")
    os.execv(sys.executable, [sys.executable, "-m", "BrandrdXMusic"])


# ── /logs ─────────────────────────────────────────────────────────────────────

@app.on_message(filters.command("logs"))
@sudo_only
async def logs_command(client: Client, message: Message):
    log_file = "logs/bot.log"
    if not os.path.exists(log_file):
        await message.reply_text("❌ No log file found.")
        return
    try:
        await message.reply_document(
            document=log_file,
            caption="📋 **Bot Logs**",
        )
    except Exception as e:
        await message.reply_text(f"❌ Error sending logs: `{e}`")
