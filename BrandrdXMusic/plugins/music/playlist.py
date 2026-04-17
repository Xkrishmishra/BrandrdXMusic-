"""
🎵 Playlist Plugin — /playlist command
Adds multiple tracks from a YouTube playlist to the queue.
"""
import asyncio

from pyrogram import Client, filters
from pyrogram.types import Message

from BrandrdXMusic import app, LOGGER
from BrandrdXMusic.core.call import Track, add_to_queue, get_queue
from BrandrdXMusic.utils.youtube import YouTubeAPI
from BrandrdXMusic.utils.keyboards import music_controls
from BrandrdXMusic.utils.helpers import flood_control, time_to_seconds
from config import PLAYLIST_LIMIT, DURATION_LIMIT

ytapi = YouTubeAPI()


@app.on_message(filters.command("playlist") & filters.group)
@flood_control
async def playlist_command(client: Client, message: Message):
    args = message.command
    if len(args) < 2:
        await message.reply_text(
            "📋 **Usage:** `/playlist <YouTube playlist URL>`\n\n"
            "**Example:**\n"
            "`/playlist https://youtube.com/playlist?list=PL...`"
        )
        return

    url = args[1]
    if "playlist" not in url and "list=" not in url:
        await message.reply_text("❌ Please provide a valid YouTube **playlist URL**.")
        return

    status = await message.reply_text(
        f"📋 **Loading playlist…**\n"
        f"_(Max: {PLAYLIST_LIMIT} tracks)_"
    )

    user = message.from_user

    try:
        video_ids = await ytapi.playlist(url, PLAYLIST_LIMIT, user.id)
        if not video_ids:
            await status.edit_text("❌ Could not fetch playlist. Is it public?")
            return

        await status.edit_text(
            f"⬇️ **Found {len(video_ids)} tracks.** Adding to queue…"
        )

        added = 0
        failed = 0
        first_track = None

        for vid_id in video_ids:
            try:
                track_info, vidid = await ytapi.track(vid_id, videoid=True)
                dur_sec = time_to_seconds(track_info.get("duration_min", "0:00"))

                if dur_sec > DURATION_LIMIT * 60:
                    failed += 1
                    continue

                file_path, success = await ytapi.download(vid_id, status, videoid=True)
                if not success or not file_path:
                    failed += 1
                    continue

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

                position = await add_to_queue(message.chat.id, track)
                added += 1
                if position == 1:
                    first_track = track

                # Small delay to avoid hammering API
                await asyncio.sleep(0.5)

            except Exception as e:
                LOGGER.warning(f"Playlist track {vid_id} error: {e}")
                failed += 1
                continue

        await status.delete()

        if added == 0:
            await message.reply_text("❌ **No tracks could be added.** All failed or exceeded duration limit.")
            return

        state = get_queue(message.chat.id)
        caption = (
            f"📋 **Playlist Added!**\n\n"
            f"✅ **Added:** `{added}` tracks\n"
            f"❌ **Failed/Skipped:** `{failed}` tracks\n\n"
        )

        if first_track:
            caption += (
                f"🎵 **Now Playing:**\n"
                f"`{first_track.title}`\n\n"
            )

        caption += f"**Requested by:** [{user.first_name}](tg://user?id={user.id})"

        try:
            thumb = first_track.thumb if first_track else None
            if thumb:
                await message.reply_photo(
                    photo=thumb,
                    caption=caption,
                    reply_markup=music_controls(message.chat.id),
                )
            else:
                await message.reply_text(
                    caption,
                    reply_markup=music_controls(message.chat.id),
                )
        except Exception:
            await message.reply_text(
                caption,
                reply_markup=music_controls(message.chat.id),
            )

    except Exception as e:
        LOGGER.error(f"/playlist error: {e}", exc_info=True)
        await status.edit_text(f"❌ **Error:** `{e}`")
