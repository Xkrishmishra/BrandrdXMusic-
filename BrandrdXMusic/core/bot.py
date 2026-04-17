import asyncio
import importlib
import os
import time

from pyrogram import idle
from BrandrdXMusic import app, LOGGER
from BrandrdXMusic.database.mongodb import init_db
from config import BOT_NAME, LOG_GROUP_ID


START_TIME = time.time()


class BrandrdXMusic:
    """Main bot lifecycle manager."""

    async def start(self):
        LOGGER.info("Connecting to Telegram…")
        await app.start()

        me = await app.get_me()
        LOGGER.info(f"Logged in as @{me.username} ({me.id})")

        # Database
        await init_db()
        LOGGER.info("Database connected.")

        # Notify log group
        if LOG_GROUP_ID:
            try:
                await app.send_message(
                    LOG_GROUP_ID,
                    f"<b>✅ {BOT_NAME} started!</b>\n"
                    f"<code>@{me.username}</code> is online and ready.",
                )
            except Exception:
                pass

        LOGGER.info(f"{BOT_NAME} is running. Press Ctrl+C to stop.")
        await idle()
        await self.stop()

    async def stop(self):
        LOGGER.info("Shutting down…")
        if LOG_GROUP_ID:
            try:
                await app.send_message(LOG_GROUP_ID, "⛔ Bot stopped.")
            except Exception:
                pass
        await app.stop()
        LOGGER.info("Goodbye!")
