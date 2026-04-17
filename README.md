# 🎵 BrandrdXMusic

> Production-ready Music + Group Management Telegram Bot  
> Built with **Pyrogram** + **PyTgCalls** + **MongoDB**

---

## ✨ Features

| Category | Features |
|---|---|
| 🎵 Music | YouTube search & play, queue system, playlist support, inline controls |
| 👮 Moderation | Ban, mute, kick, warn (auto-ban on limit), gban |
| 🛡️ Anti-Spam | Flood control, link filter, NSFW filter, blocked words |
| 📊 Stats | Group analytics, top users, user info |
| 🔐 Security | Owner + sudo system, gban enforcement |
| 📢 Broadcast | Message users + groups (sudo only) |

## 🚀 Quick Start

```bash
git clone https://github.com/YOUR_USERNAME/BrandrdXMusic
cd BrandrdXMusic
cp .env.example .env
# Edit .env with your credentials
pip install -r requirements.txt
python -m BrandrdXMusic
```

See **INSTALL.html** for full Termux, VPS, and Docker instructions.

## 📋 Requirements

- Python 3.10+
- FFmpeg
- MongoDB (Atlas free tier works)
- Telegram API credentials

## 🔧 Configuration

Copy `.env.example` to `.env` and fill in:

| Variable | Description |
|---|---|
| `API_ID` | From my.telegram.org |
| `API_HASH` | From my.telegram.org |
| `BOT_TOKEN` | From @BotFather |
| `MONGO_DB_URI` | MongoDB connection string |
| `OWNER_ID` | Your Telegram user ID |
| `LOG_GROUP_ID` | Group ID for admin logs |

## 📦 Dependencies

```
pyrogram, TgCrypto, py-tgcalls, motor, yt-dlp, youtubesearchpython, aiohttp, python-dotenv
```

## 🐳 Docker

```bash
cp .env.example .env && nano .env
docker-compose up -d
```

---

Made with ❤️ for the Telegram community
