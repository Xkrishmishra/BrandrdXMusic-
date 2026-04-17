"""
YouTube search and download layer.
Compatible with BrandrdXMusic's existing API setup.
"""
import asyncio
import os
import re
from typing import Union

import aiohttp
import yt_dlp
from pyrogram.enums import MessageEntityType
from pyrogram.types import Message

from BrandrdXMusic import LOGGER
from BrandrdXMusic.utils.formatters import time_to_seconds

try:
    from py_yt import VideosSearch
except ImportError:
    from youtubesearchpython.__future__ import VideosSearch


API_URL = "https://shrutibots.site"
DOWNLOAD_DIR = "downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)


# ── Download helpers ──────────────────────────────────────────────────────────

async def _extract_video_id(link: str) -> str:
    """Extract YouTube video ID from various URL formats."""
    if "v=" in link:
        return link.split("v=")[-1].split("&")[0]
    if "youtu.be/" in link:
        return link.split("youtu.be/")[-1].split("?")[0]
    return link  # assume raw ID


async def _download_via_api(video_id: str, media_type: str) -> str | None:
    """Try shrutibots API first."""
    ext = "mp3" if media_type == "audio" else "mp4"
    file_path = os.path.join(DOWNLOAD_DIR, f"{video_id}.{ext}")
    if os.path.exists(file_path) and os.path.getsize(file_path) > 0:
        return file_path

    try:
        async with aiohttp.ClientSession() as session:
            params = {"url": video_id, "type": media_type}
            async with session.get(
                f"{API_URL}/download",
                params=params,
                timeout=aiohttp.ClientTimeout(total=7),
            ) as resp:
                if resp.status != 200:
                    return None
                data = await resp.json()
                token = data.get("download_token")
                if not token:
                    return None

            stream_url = f"{API_URL}/stream/{video_id}?type={media_type}&token={token}"
            async with session.get(
                stream_url, timeout=aiohttp.ClientTimeout(total=300)
            ) as file_resp:
                # Handle redirect
                if file_resp.status == 302:
                    redir = file_resp.headers.get("Location")
                    if redir:
                        async with session.get(redir) as final:
                            if final.status != 200:
                                return None
                            file_resp = final
                    else:
                        return None

                if file_resp.status != 200:
                    return None

                with open(file_path, "wb") as f:
                    async for chunk in file_resp.content.iter_chunked(16384):
                        f.write(chunk)

        if os.path.exists(file_path) and os.path.getsize(file_path) > 0:
            return file_path
    except Exception as e:
        LOGGER.warning(f"API download failed ({video_id}): {e}")

    if os.path.exists(file_path):
        try:
            os.remove(file_path)
        except Exception:
            pass
    return None


async def _download_via_ytdlp(link: str, audio_only: bool = True) -> str | None:
    """Fallback: direct yt-dlp download."""
    ext = "mp3" if audio_only else "mp4"
    video_id = await _extract_video_id(link)
    file_path = os.path.join(DOWNLOAD_DIR, f"{video_id}.{ext}")

    if os.path.exists(file_path) and os.path.getsize(file_path) > 0:
        return file_path

    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "outtmpl": file_path,
    }
    if audio_only:
        ydl_opts.update({
            "format": "bestaudio/best",
            "postprocessors": [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }],
        })
    else:
        ydl_opts["format"] = "best[ext=mp4]/best"

    try:
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, lambda: yt_dlp.YoutubeDL(ydl_opts).download([link]))
        # yt-dlp may append .mp3 to the path
        for candidate in [file_path, file_path + f".{ext}"]:
            if os.path.exists(candidate) and os.path.getsize(candidate) > 0:
                return candidate
    except Exception as e:
        LOGGER.error(f"yt-dlp fallback failed: {e}")

    return None


async def download_song(link: str) -> str | None:
    video_id = await _extract_video_id(link)
    result = await _download_via_api(video_id, "audio")
    if not result:
        LOGGER.info(f"API failed, falling back to yt-dlp for {video_id}")
        result = await _download_via_ytdlp(link, audio_only=True)
    return result


async def download_video(link: str) -> str | None:
    video_id = await _extract_video_id(link)
    result = await _download_via_api(video_id, "video")
    if not result:
        result = await _download_via_ytdlp(link, audio_only=False)
    return result


async def shell_cmd(cmd: str) -> str:
    proc = await asyncio.create_subprocess_shell(
        cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    out, err = await proc.communicate()
    if err:
        decoded = err.decode("utf-8")
        if "unavailable videos are hidden" in decoded.lower():
            return out.decode("utf-8")
        return decoded
    return out.decode("utf-8")


# ── YouTubeAPI class ──────────────────────────────────────────────────────────

class YouTubeAPI:
    def __init__(self):
        self.base = "https://www.youtube.com/watch?v="
        self.regex = r"(?:youtube\.com|youtu\.be)"
        self.listbase = "https://youtube.com/playlist?list="
        self.reg = re.compile(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])")

    async def exists(self, link: str, videoid: Union[bool, str] = None) -> bool:
        if videoid:
            link = self.base + link
        return bool(re.search(self.regex, link))

    async def url(self, message: Message) -> str | None:
        messages = [message]
        if message.reply_to_message:
            messages.append(message.reply_to_message)
        for msg in messages:
            if msg.entities:
                for entity in msg.entities:
                    if entity.type == MessageEntityType.URL:
                        text = msg.text or msg.caption
                        return text[entity.offset: entity.offset + entity.length]
            if msg.caption_entities:
                for entity in msg.caption_entities:
                    if entity.type == MessageEntityType.TEXT_LINK:
                        return entity.url
        return None

    def _clean_link(self, link: str, videoid=None) -> str:
        if videoid:
            link = self.base + link
        if "&" in link:
            link = link.split("&")[0]
        return link

    async def details(self, link: str, videoid=None):
        link = self._clean_link(link, videoid)
        results = VideosSearch(link, limit=1)
        for r in (await results.next())["result"]:
            dur_min = r["duration"]
            return (
                r["title"],
                dur_min,
                int(time_to_seconds(dur_min)) if dur_min else 0,
                r["thumbnails"][0]["url"].split("?")[0],
                r["id"],
            )

    async def title(self, link: str, videoid=None) -> str:
        link = self._clean_link(link, videoid)
        results = VideosSearch(link, limit=1)
        for r in (await results.next())["result"]:
            return r["title"]

    async def duration(self, link: str, videoid=None) -> str:
        link = self._clean_link(link, videoid)
        results = VideosSearch(link, limit=1)
        for r in (await results.next())["result"]:
            return r["duration"]

    async def thumbnail(self, link: str, videoid=None) -> str:
        link = self._clean_link(link, videoid)
        results = VideosSearch(link, limit=1)
        for r in (await results.next())["result"]:
            return r["thumbnails"][0]["url"].split("?")[0]

    async def video(self, link: str, videoid=None):
        link = self._clean_link(link, videoid)
        try:
            f = await download_video(link)
            return (1, f) if f else (0, "Video download failed")
        except Exception as e:
            return 0, str(e)

    async def playlist(self, link: str, limit: int, user_id: int, videoid=None) -> list:
        if videoid:
            link = self.listbase + link
        if "&" in link:
            link = link.split("&")[0]
        raw = await shell_cmd(
            f"yt-dlp -i --get-id --flat-playlist --playlist-end {limit} --skip-download {link}"
        )
        return [k for k in raw.split("\n") if k.strip()]

    async def track(self, link: str, videoid=None) -> tuple[dict, str]:
        link = self._clean_link(link, videoid)
        results = VideosSearch(link, limit=1)
        for r in (await results.next())["result"]:
            track_details = {
                "title": r["title"],
                "link": r["link"],
                "vidid": r["id"],
                "duration_min": r["duration"],
                "thumb": r["thumbnails"][0]["url"].split("?")[0],
            }
            return track_details, r["id"]

    async def formats(self, link: str, videoid=None):
        link = self._clean_link(link, videoid)
        ydl = yt_dlp.YoutubeDL({"quiet": True})
        with ydl:
            info = ydl.extract_info(link, download=False)
            available = []
            for fmt in info["formats"]:
                try:
                    if "dash" not in str(fmt["format"]).lower():
                        available.append({
                            "format": fmt["format"],
                            "filesize": fmt.get("filesize"),
                            "format_id": fmt["format_id"],
                            "ext": fmt["ext"],
                            "format_note": fmt["format_note"],
                            "yturl": link,
                        })
                except Exception:
                    continue
        return available, link

    async def slider(self, link: str, query_type: int, videoid=None):
        link = self._clean_link(link, videoid)
        a = VideosSearch(link, limit=10)
        results = (await a.next()).get("result", [])
        r = results[query_type]
        return r["title"], r["duration"], r["thumbnails"][0]["url"].split("?")[0], r["id"]

    async def download(
        self,
        link: str,
        mystic,
        video: Union[bool, str] = None,
        videoid: Union[bool, str] = None,
        songaudio: Union[bool, str] = None,
        songvideo: Union[bool, str] = None,
        format_id: Union[bool, str] = None,
        title: Union[bool, str] = None,
    ) -> tuple[str | None, bool]:
        if videoid:
            link = self.base + link
        try:
            f = await download_video(link) if video else await download_song(link)
            return (f, True) if f else (None, False)
        except Exception:
            return None, False
