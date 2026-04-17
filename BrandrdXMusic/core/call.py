"""
Core music engine: queue management + PyTgCalls voice-chat integration.
"""
import asyncio
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from pytgcalls import PyTgCalls, idle
from pytgcalls.types import (
    AudioPiped,
    AudioVideoPiped,
    MediaStream,
    StreamType,
)
from pytgcalls.exceptions import (
    AlreadyJoinedError,
    NoActiveGroupCall,
    NotInCallError,
)

from pyrogram import Client
from BrandrdXMusic import app, LOGGER
from config import DURATION_LIMIT


@dataclass
class Track:
    title: str
    duration: str        # human-readable
    duration_sec: int
    thumb: str
    vidid: str
    link: str
    file: Optional[str] = None
    requested_by: int = 0
    requested_name: str = "Unknown"


@dataclass
class QueueState:
    tracks: List[Track] = field(default_factory=list)
    current: Optional[Track] = None
    paused: bool = False
    loop: bool = False


# Global state
_queues: Dict[int, QueueState] = {}

# PyTgCalls instance (initialised after app.start())
call_py: Optional[PyTgCalls] = None


def get_queue(chat_id: int) -> QueueState:
    if chat_id not in _queues:
        _queues[chat_id] = QueueState()
    return _queues[chat_id]


def clear_queue(chat_id: int):
    _queues.pop(chat_id, None)


def init_call_py(client: Client) -> PyTgCalls:
    global call_py
    call_py = PyTgCalls(client)
    return call_py


# ── Playback ──────────────────────────────────────────────────────────────────

async def stream_track(chat_id: int, track: Track):
    """Stream a Track in the voice chat."""
    state = get_queue(chat_id)
    state.current = track

    audio_stream = MediaStream(
        track.file,
        audio_flags=MediaStream.Flags.IGNORE if not track.file else MediaStream.Flags.AUTO_DETECT,
    )

    try:
        await call_py.join_group_call(
            chat_id,
            audio_stream,
            stream_type=StreamType().local_stream,
        )
    except AlreadyJoinedError:
        await call_py.change_stream(chat_id, audio_stream)
    except NoActiveGroupCall:
        raise RuntimeError("No active voice chat in this group.")
    except Exception as e:
        LOGGER.error(f"Stream error in {chat_id}: {e}")
        raise


async def play_next(chat_id: int) -> Optional[Track]:
    """Dequeue and play next track. Returns None if queue is empty."""
    state = get_queue(chat_id)
    if state.loop and state.current:
        await stream_track(chat_id, state.current)
        return state.current
    if not state.tracks:
        state.current = None
        try:
            await call_py.leave_group_call(chat_id)
        except Exception:
            pass
        return None
    nxt = state.tracks.pop(0)
    await stream_track(chat_id, nxt)
    return nxt


async def add_to_queue(chat_id: int, track: Track) -> int:
    """Add a track. Returns position in queue (1 = now playing)."""
    state = get_queue(chat_id)
    if state.current is None and not state.tracks:
        await stream_track(chat_id, track)
        return 1
    state.tracks.append(track)
    return len(state.tracks) + 1  # position after current


async def pause_stream(chat_id: int):
    state = get_queue(chat_id)
    await call_py.pause_stream(chat_id)
    state.paused = True


async def resume_stream(chat_id: int):
    state = get_queue(chat_id)
    await call_py.resume_stream(chat_id)
    state.paused = False


async def skip_stream(chat_id: int) -> Optional[Track]:
    return await play_next(chat_id)


async def stop_stream(chat_id: int):
    clear_queue(chat_id)
    try:
        await call_py.leave_group_call(chat_id)
    except Exception:
        pass
