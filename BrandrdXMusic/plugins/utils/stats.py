"""
📊 Stats & Info Plugin
Commands: /stats /top /id /info /filter /filters
"""
from datetime import datetime

from pyrogram import Client, filters
from pyrogram.types import Message
from pyrogram.enums import ChatType

from BrandrdXMusic import app
from BrandrdXMusic.database import (
    get_all_users, get_all_groups, get_top_users,
    get_user, increment_activity,
    add_filter, get_all_filters, del_filter,
)
from BrandrdXMusic.utils.helpers import admin_only, is_admin


# ── Track every group message for activity ────────────────────────────────────

@app.on_message(filters.group & ~filters.service, group=99)
async def track_activity(client: Client, message: Message):
    if message.from_user:
        await increment_activity(message.chat.id, message.from_user.id)


# ── /stats ────────────────────────────────────────────────────────────────────

@app.on_message(filters.command("stats"))
async def stats_command(client: Client, message: Message):
    users = await get_all_users()
    groups = await get_all_groups()

    if message.chat.type in (ChatType.GROUP, ChatType.SUPERGROUP):
        # Group-specific stats
        try:
            chat = await client.get_chat(message.chat.id)
            count = await client.get_chat_members_count(message.chat.id)
            top = await get_top_users(message.chat.id, 5)
            top_lines = []
            medals = ["🥇", "🥈", "🥉", "4️⃣", "5️⃣"]
            for i, entry in enumerate(top):
                try:
                    u = await client.get_users(entry["user_id"])
                    name = u.first_name
                except Exception:
                    name = f"User {entry['user_id']}"
                top_lines.append(f"  {medals[i]} {name} — `{entry['count']}` msgs")

            top_text = "\n".join(top_lines) if top_lines else "  No data yet."
            await message.reply_text(
                f"📊 **Group Statistics**\n\n"
                f"**Chat:** {chat.title}\n"
                f"**Members:** `{count}`\n\n"
                f"**Top Active Users:**\n{top_text}"
            )
        except Exception as e:
            await message.reply_text(f"❌ Error: `{e}`")
    else:
        # Global stats (DM)
        await message.reply_text(
            f"📊 **Bot Statistics**\n\n"
            f"👤 **Total Users:** `{len(users)}`\n"
            f"💬 **Total Groups:** `{len(groups)}`"
        )


# ── /top ──────────────────────────────────────────────────────────────────────

@app.on_message(filters.command("top") & filters.group)
async def top_command(client: Client, message: Message):
    top = await get_top_users(message.chat.id, 10)
    if not top:
        await message.reply_text("📊 No activity tracked yet.")
        return

    lines = ["🏆 **Most Active Users**\n"]
    medals = ["🥇", "🥈", "🥉"] + [f"{i}️⃣" for i in range(4, 11)]
    for i, entry in enumerate(top):
        try:
            u = await client.get_users(entry["user_id"])
            name = u.first_name
            mention = f"[{name}](tg://user?id={u.id})"
        except Exception:
            mention = f"User `{entry['user_id']}`"
        lines.append(f"{medals[i]} {mention} — `{entry['count']}` messages")

    await message.reply_text("\n".join(lines))


# ── /id ───────────────────────────────────────────────────────────────────────

@app.on_message(filters.command("id"))
async def id_command(client: Client, message: Message):
    lines = []
    if message.reply_to_message and message.reply_to_message.from_user:
        u = message.reply_to_message.from_user
        lines.append(f"👤 **User ID:** `{u.id}`")
        lines.append(f"**Name:** {u.first_name}")
        if u.username:
            lines.append(f"**Username:** @{u.username}")
    else:
        u = message.from_user
        lines.append(f"👤 **Your ID:** `{u.id}`")
    if message.chat.type != ChatType.PRIVATE:
        lines.append(f"\n💬 **Chat ID:** `{message.chat.id}`")
    await message.reply_text("\n".join(lines))


# ── /info ─────────────────────────────────────────────────────────────────────

@app.on_message(filters.command("info"))
async def info_command(client: Client, message: Message):
    if message.reply_to_message and message.reply_to_message.from_user:
        target = message.reply_to_message.from_user
    else:
        args = message.command
        if len(args) > 1:
            try:
                target = await client.get_users(int(args[1]) if args[1].isdigit() else args[1].lstrip("@"))
            except Exception:
                await message.reply_text("❌ User not found.")
                return
        else:
            target = message.from_user

    db_user = await get_user(target.id)
    lines = [
        f"👤 **User Info**\n",
        f"**Name:** [{target.first_name}](tg://user?id={target.id})",
        f"**ID:** `{target.id}`",
    ]
    if target.username:
        lines.append(f"**Username:** @{target.username}")
    if target.is_bot:
        lines.append("**Type:** 🤖 Bot")
    if db_user and db_user.get("updated_at"):
        lines.append(f"**Last seen (bot):** {db_user['updated_at'].strftime('%Y-%m-%d %H:%M')}")
    if message.chat.type != ChatType.PRIVATE:
        try:
            member = await client.get_chat_member(message.chat.id, target.id)
            lines.append(f"**Status:** `{member.status.name.title()}`")
            if member.joined_date:
                lines.append(f"**Joined:** {member.joined_date.strftime('%Y-%m-%d')}")
        except Exception:
            pass

    await message.reply_text("\n".join(lines))


# ── /filter ───────────────────────────────────────────────────────────────────

@app.on_message(filters.command("filter") & filters.group)
@admin_only
async def filter_add(client: Client, message: Message):
    args = message.text.split(None, 2)
    if len(args) < 3:
        await message.reply_text("❌ **Usage:** `/filter <keyword> <reply text>`")
        return
    keyword, reply_text = args[1], args[2]
    await add_filter(message.chat.id, keyword, reply_text)
    await message.reply_text(f"✅ Filter added for keyword: `{keyword}`")


@app.on_message(filters.command("filters") & filters.group)
async def filter_list(client: Client, message: Message):
    all_f = await get_all_filters(message.chat.id)
    if not all_f:
        await message.reply_text("📋 No filters set in this group.")
        return
    lines = ["📋 **Active Filters:**\n"]
    for f in all_f:
        lines.append(f"• `{f['keyword']}`")
    await message.reply_text("\n".join(lines))


@app.on_message(filters.command("delfilter") & filters.group)
@admin_only
async def filter_del(client: Client, message: Message):
    args = message.command
    if len(args) < 2:
        await message.reply_text("❌ **Usage:** `/delfilter <keyword>`")
        return
    await del_filter(message.chat.id, args[1])
    await message.reply_text(f"🗑️ Filter removed: `{args[1]}`")
