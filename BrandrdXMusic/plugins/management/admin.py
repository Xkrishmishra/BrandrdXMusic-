"""
👮 Group Management Plugin
Commands: /ban /unban /mute /unmute /kick /warn /unwarn /warns /resetwarns
"""
from datetime import datetime, timedelta

from pyrogram import Client, filters
from pyrogram.types import Message, ChatPermissions
from pyrogram.errors import (
    UserAdminInvalid, ChatAdminRequired, PeerIdInvalid,
    UserNotParticipant, FloodWait
)

from BrandrdXMusic import app, LOGGER
from BrandrdXMusic.utils.helpers import admin_only, is_sudo
from BrandrdXMusic.database import add_warn, get_warns, reset_warns
from config import WARN_LIMIT, LOG_GROUP_ID, BOT_NAME


# ── Helpers ───────────────────────────────────────────────────────────────────

async def resolve_target(client: Client, message: Message):
    """Returns (user_id, first_name, reason) from reply or argument."""
    reason = "No reason provided"
    if message.reply_to_message:
        target = message.reply_to_message.from_user
        if not target:
            return None, None, reason
        args = message.text.split(None, 1)
        if len(args) > 1:
            reason = args[1]
        return target.id, target.first_name, reason

    args = message.text.split(None, 2)
    if len(args) < 2:
        return None, None, reason
    try:
        uid = int(args[1])
        try:
            user = await client.get_users(uid)
            fname = user.first_name
        except Exception:
            fname = str(uid)
        if len(args) > 2:
            reason = args[2]
        return uid, fname, reason
    except ValueError:
        try:
            user = await client.get_users(args[1].lstrip("@"))
            if len(args) > 2:
                reason = args[2]
            return user.id, user.first_name, reason
        except Exception:
            return None, None, reason


async def log_action(client: Client, action: str, chat, actor, target_id: int, target_name: str, reason: str):
    if not LOG_GROUP_ID:
        return
    try:
        await client.send_message(
            LOG_GROUP_ID,
            f"<b>🔨 {action}</b>\n"
            f"<b>Chat:</b> {chat.title} (<code>{chat.id}</code>)\n"
            f"<b>Admin:</b> {actor.first_name} (<code>{actor.id}</code>)\n"
            f"<b>User:</b> {target_name} (<code>{target_id}</code>)\n"
            f"<b>Reason:</b> {reason}",
        )
    except Exception:
        pass


# ── /ban ──────────────────────────────────────────────────────────────────────

@app.on_message(filters.command("ban") & filters.group)
@admin_only
async def ban_command(client: Client, message: Message):
    uid, fname, reason = await resolve_target(client, message)
    if not uid:
        await message.reply_text("❌ **Usage:** `/ban <reply/ID/username> [reason]`")
        return
    if is_sudo(uid):
        await message.reply_text("⛔ Cannot ban a sudo user.")
        return
    try:
        await client.ban_chat_member(message.chat.id, uid)
        await reset_warns(message.chat.id, uid)
        await message.reply_text(
            f"🚫 **Banned:** [{fname}](tg://user?id={uid})\n"
            f"**Reason:** {reason}"
        )
        await log_action(client, "BAN", message.chat, message.from_user, uid, fname, reason)
    except UserAdminInvalid:
        await message.reply_text("❌ Can't ban an admin.")
    except Exception as e:
        await message.reply_text(f"❌ Error: `{e}`")


# ── /unban ────────────────────────────────────────────────────────────────────

@app.on_message(filters.command("unban") & filters.group)
@admin_only
async def unban_command(client: Client, message: Message):
    uid, fname, _ = await resolve_target(client, message)
    if not uid:
        await message.reply_text("❌ **Usage:** `/unban <ID/username>`")
        return
    try:
        await client.unban_chat_member(message.chat.id, uid)
        await message.reply_text(f"✅ **Unbanned:** [{fname}](tg://user?id={uid})")
    except Exception as e:
        await message.reply_text(f"❌ Error: `{e}`")


# ── /mute ─────────────────────────────────────────────────────────────────────

@app.on_message(filters.command("mute") & filters.group)
@admin_only
async def mute_command(client: Client, message: Message):
    uid, fname, reason = await resolve_target(client, message)
    if not uid:
        await message.reply_text("❌ **Usage:** `/mute <reply/ID/username> [reason]`")
        return
    if is_sudo(uid):
        await message.reply_text("⛔ Cannot mute a sudo user.")
        return
    try:
        await client.restrict_chat_member(
            message.chat.id,
            uid,
            ChatPermissions(),  # all False = full mute
        )
        await message.reply_text(
            f"🔇 **Muted:** [{fname}](tg://user?id={uid})\n"
            f"**Reason:** {reason}"
        )
        await log_action(client, "MUTE", message.chat, message.from_user, uid, fname, reason)
    except UserAdminInvalid:
        await message.reply_text("❌ Can't mute an admin.")
    except Exception as e:
        await message.reply_text(f"❌ Error: `{e}`")


# ── /unmute ───────────────────────────────────────────────────────────────────

@app.on_message(filters.command("unmute") & filters.group)
@admin_only
async def unmute_command(client: Client, message: Message):
    uid, fname, _ = await resolve_target(client, message)
    if not uid:
        await message.reply_text("❌ **Usage:** `/unmute <reply/ID/username>`")
        return
    try:
        await client.restrict_chat_member(
            message.chat.id,
            uid,
            ChatPermissions(
                can_send_messages=True,
                can_send_media_messages=True,
                can_send_other_messages=True,
                can_add_web_page_previews=True,
            ),
        )
        await message.reply_text(f"🔊 **Unmuted:** [{fname}](tg://user?id={uid})")
    except Exception as e:
        await message.reply_text(f"❌ Error: `{e}`")


# ── /kick ─────────────────────────────────────────────────────────────────────

@app.on_message(filters.command("kick") & filters.group)
@admin_only
async def kick_command(client: Client, message: Message):
    uid, fname, reason = await resolve_target(client, message)
    if not uid:
        await message.reply_text("❌ **Usage:** `/kick <reply/ID/username> [reason]`")
        return
    if is_sudo(uid):
        await message.reply_text("⛔ Cannot kick a sudo user.")
        return
    try:
        await client.ban_chat_member(message.chat.id, uid)
        await client.unban_chat_member(message.chat.id, uid)
        await message.reply_text(
            f"👢 **Kicked:** [{fname}](tg://user?id={uid})\n"
            f"**Reason:** {reason}"
        )
        await log_action(client, "KICK", message.chat, message.from_user, uid, fname, reason)
    except UserAdminInvalid:
        await message.reply_text("❌ Can't kick an admin.")
    except Exception as e:
        await message.reply_text(f"❌ Error: `{e}`")


# ── /warn ─────────────────────────────────────────────────────────────────────

@app.on_message(filters.command("warn") & filters.group)
@admin_only
async def warn_command(client: Client, message: Message):
    uid, fname, reason = await resolve_target(client, message)
    if not uid:
        await message.reply_text("❌ **Usage:** `/warn <reply/ID/username> [reason]`")
        return
    if is_sudo(uid):
        await message.reply_text("⛔ Cannot warn a sudo user.")
        return

    warn_count = await add_warn(message.chat.id, uid, reason)

    if warn_count >= WARN_LIMIT:
        try:
            await client.ban_chat_member(message.chat.id, uid)
            await reset_warns(message.chat.id, uid)
            await message.reply_text(
                f"🚫 **Auto-banned** [{fname}](tg://user?id={uid})\n"
                f"Reached {WARN_LIMIT}/{WARN_LIMIT} warnings.\n"
                f"**Last reason:** {reason}"
            )
            await log_action(client, "AUTO-BAN (warns)", message.chat, message.from_user, uid, fname, reason)
        except Exception as e:
            await message.reply_text(f"❌ Error during auto-ban: `{e}`")
    else:
        await message.reply_text(
            f"⚠️ **Warned:** [{fname}](tg://user?id={uid})\n"
            f"**Warns:** `{warn_count}/{WARN_LIMIT}`\n"
            f"**Reason:** {reason}"
        )
        await log_action(client, "WARN", message.chat, message.from_user, uid, fname, reason)


# ── /warns ────────────────────────────────────────────────────────────────────

@app.on_message(filters.command("warns") & filters.group)
async def warns_command(client: Client, message: Message):
    uid, fname, _ = await resolve_target(client, message)
    if not uid:
        uid = message.from_user.id
        fname = message.from_user.first_name

    warns = await get_warns(message.chat.id, uid)
    if not warns:
        await message.reply_text(f"✅ [{fname}](tg://user?id={uid}) has **no warnings**.")
        return

    lines = [f"⚠️ **Warnings for [{fname}](tg://user?id={uid}):** `{len(warns)}/{WARN_LIMIT}`\n"]
    for i, w in enumerate(warns, 1):
        date = w["date"].strftime("%Y-%m-%d") if isinstance(w.get("date"), datetime) else "Unknown"
        lines.append(f"{i}. {w.get('reason', 'No reason')} — `{date}`")
    await message.reply_text("\n".join(lines))


# ── /resetwarns ───────────────────────────────────────────────────────────────

@app.on_message(filters.command("resetwarns") & filters.group)
@admin_only
async def resetwarns_command(client: Client, message: Message):
    uid, fname, _ = await resolve_target(client, message)
    if not uid:
        await message.reply_text("❌ **Usage:** `/resetwarns <reply/ID/username>`")
        return
    await reset_warns(message.chat.id, uid)
    await message.reply_text(f"✅ **Warnings reset** for [{fname}](tg://user?id={uid})")
