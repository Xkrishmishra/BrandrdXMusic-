"""
MongoDB database layer for BrandrdXMusic.
Collections: users, groups, warns, active_chats, filters
"""
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorClient
from config import MONGO_DB_URI
from BrandrdXMusic import LOGGER

_client: AsyncIOMotorClient = None
_db = None


async def init_db():
    global _client, _db
    try:
        _client = AsyncIOMotorClient(MONGO_DB_URI)
        _db = _client["brandrdxmusic"]
        # Ping to verify connection
        await _client.admin.command("ping")
        LOGGER.info("MongoDB connected successfully.")
    except Exception as e:
        LOGGER.error(f"MongoDB connection failed: {e}")
        raise


def get_db():
    return _db


# ── Users ─────────────────────────────────────────────────────────────────────

async def add_user(user_id: int, user_data: dict):
    col = _db["users"]
    await col.update_one(
        {"user_id": user_id},
        {"$set": {**user_data, "user_id": user_id, "updated_at": datetime.utcnow()}},
        upsert=True,
    )


async def get_user(user_id: int) -> dict | None:
    return await _db["users"].find_one({"user_id": user_id})


async def get_all_users() -> list[dict]:
    return await _db["users"].find({}).to_list(length=None)


# ── Groups ────────────────────────────────────────────────────────────────────

async def add_group(chat_id: int, chat_data: dict):
    await _db["groups"].update_one(
        {"chat_id": chat_id},
        {"$set": {**chat_data, "chat_id": chat_id, "updated_at": datetime.utcnow()}},
        upsert=True,
    )


async def get_group(chat_id: int) -> dict | None:
    return await _db["groups"].find_one({"chat_id": chat_id})


async def get_all_groups() -> list[dict]:
    return await _db["groups"].find({}).to_list(length=None)


# ── Warnings ──────────────────────────────────────────────────────────────────

async def add_warn(chat_id: int, user_id: int, reason: str = "No reason") -> int:
    col = _db["warns"]
    doc = await col.find_one({"chat_id": chat_id, "user_id": user_id})
    warns = (doc.get("warns", []) if doc else [])
    warns.append({"reason": reason, "date": datetime.utcnow()})
    await col.update_one(
        {"chat_id": chat_id, "user_id": user_id},
        {"$set": {"warns": warns}},
        upsert=True,
    )
    return len(warns)


async def get_warns(chat_id: int, user_id: int) -> list:
    doc = await _db["warns"].find_one({"chat_id": chat_id, "user_id": user_id})
    return doc.get("warns", []) if doc else []


async def reset_warns(chat_id: int, user_id: int):
    await _db["warns"].update_one(
        {"chat_id": chat_id, "user_id": user_id},
        {"$set": {"warns": []}},
        upsert=True,
    )


# ── Activity tracking ─────────────────────────────────────────────────────────

async def increment_activity(chat_id: int, user_id: int):
    await _db["activity"].update_one(
        {"chat_id": chat_id, "user_id": user_id},
        {"$inc": {"count": 1}},
        upsert=True,
    )


async def get_top_users(chat_id: int, limit: int = 10) -> list[dict]:
    cursor = _db["activity"].find({"chat_id": chat_id}).sort("count", -1).limit(limit)
    return await cursor.to_list(length=None)


# ── Filters ───────────────────────────────────────────────────────────────────

async def add_filter(chat_id: int, keyword: str, reply: str):
    await _db["filters"].update_one(
        {"chat_id": chat_id, "keyword": keyword.lower()},
        {"$set": {"reply": reply}},
        upsert=True,
    )


async def get_filter(chat_id: int, keyword: str) -> str | None:
    doc = await _db["filters"].find_one(
        {"chat_id": chat_id, "keyword": keyword.lower()}
    )
    return doc["reply"] if doc else None


async def get_all_filters(chat_id: int) -> list[dict]:
    return await _db["filters"].find({"chat_id": chat_id}).to_list(length=None)


async def del_filter(chat_id: int, keyword: str):
    await _db["filters"].delete_one({"chat_id": chat_id, "keyword": keyword.lower()})
