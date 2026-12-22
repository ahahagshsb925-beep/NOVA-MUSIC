import asyncio
import logging
import os
import sqlite3
import time
from pathlib import Path

import yt_dlp
from telethon import TelegramClient
from telethon.sessions import StringSession
from pytgcalls import PyTgCalls
from pytgcalls.types import MediaStream
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.types import (
    Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("nova-music")

BOT_TOKEN = os.getenv("BOT_TOKEN")
API_ID = os.getenv("API_ID")
API_HASH = os.getenv("API_HASH")
SESSION_STRING = os.getenv("SESSION_STRING")
if not BOT_TOKEN:
    raise RuntimeError("Missing BOT_TOKEN environment variable")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
voice_client = None
voice_calls = None
DB_PATH = Path(os.getenv("DB_PATH", "nova_music.db"))
DB = sqlite3.connect(DB_PATH, check_same_thread=False)
DB.execute("PRAGMA journal_mode=WAL")
DB.executescript("""
CREATE TABLE IF NOT EXISTS queue (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    webpage_url TEXT NOT NULL,
    duration INTEGER,
    requested_by INTEGER,
    requester_name TEXT
);
CREATE TABLE IF NOT EXISTS favorites (
    user_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    webpage_url TEXT NOT NULL,
    duration INTEGER,
    PRIMARY KEY(user_id, webpage_url)
);
CREATE TABLE IF NOT EXISTS djs (
    chat_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    PRIMARY KEY(chat_id, user_id)
);
""")
DB.commit()

WELCOME = (
    "🌌 <b>أهلاً بك في NOVA MUSIC</b>\\n\\n"
    "🎧 موسيقاك… على مزاجك.\\n"
    "━━━━━━━━━━━━━━━━━━\\n"
    "🎵 ابحث عن أغنيتك وأضفها إلى قائمة الانتظار.\\n"
    "➕ أضف البوت إلى مجموعتك أو قناتك للبدء."
)

search_cache = {}
last_request = {}

def main_keyboard(username):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="➕ أضف لمجموعة", url=f"https://t.me/{username}?startgroup=true", style="primary"),
            InlineKeyboardButton(text="➕ أضف لقناة", url=f"https://t.me/{username}?startchannel=true&admin=post_messages", style="primary"),
        ],
        [
            InlineKeyboardButton(text="👨‍💻 مطور البوت", callback_data="developer", style="success"),
            InlineKeyboardButton(text="🔐 الأوامر الخاصة", callback_data="private", style="success"),
        ],
    ])

def duration_text(seconds):
    if not seconds:
        return "غير معروف"
    m, s = divmod(int(seconds), 60)
    return f"{m}:{s:02d}"

def search_youtube(query):
    options = {
        "quiet": True, "no_warnings": True, "skip_download": True,
        "noplaylist": True, "playlistend": 6,
        "default_search": "ytsearch6",
        "ignoreerrors": True,
        "extractor_args": {"youtube": {"player_client": ["tv", "web_safari"]}},
        "socket_timeout": 15,
    }
    with yt_dlp.YoutubeDL(options) as ydl:
        data = ydl.extract_info("ytsearch6:" + query, download=False)
    return data.get("entries", []) if data else []

def search_soundcloud(query):
    options = {
        "quiet": True, "no_warnings": True, "skip_download": True,
        "noplaylist": True, "playlistend": 6,
        "socket_timeout": 20,
    }
    with yt_dlp.YoutubeDL(options) as ydl:
        data = ydl.extract_info("scsearch6:" + query, download=False)
    return data.get("entries", []) if data else []

async def search_tracks(query):
    def combined_search():
        results = []
        try:
            results.extend(search_youtube(query) or [])
        except Exception as exc:
            logger.warning("YouTube search unavailable: %s", exc)
        try:
            # SoundCloud is a fallback source when YouTube blocks Railway's server.
            results.extend(search_soundcloud(query) or [])
        except Exception as exc:
            logger.warning("SoundCloud search unavailable: %s", exc)
        unique = []
        seen = set()
        for track in results:
            if not track:
                continue
            url = track.get("webpage_url") or track.get("url")
            if not url or not str(url).startswith("http") or url in seen:
                continue
            seen.add(url)
            unique.append(track)
        return unique[:12]
    return await asyncio.to_thread(combined_search)

def resolve_audio_url(webpage_url):
    options = {
        "quiet": True, "no_warnings": True, "format": "bestaudio/best",
        "noplaylist": True,
        "extractor_args": {"youtube": {"player_client": ["tv", "web_safari"]}},
        "socket_timeout": 20,
    }
    with yt_dlp.YoutubeDL(options) as ydl:
        info = ydl.extract_info(webpage_url, download=False)
    return info.get("url"), info.get("duration")

def track_keyboard(chat_id, tracks):
    rows = []
    for i, track in enumerate(tracks):
        title = (track.get("title") or "مقطع بدون عنوان")[:48]
        rows.append([InlineKeyboardButton(
            text=f"🎵 {title}",
            callback_data=f"pick:{chat_id}:{i}"
        )])
    return InlineKeyboardMarkup(inline_keyboard=rows)

async def is_admin(message):
    if not message.chat or message.chat.type == "private":
        return True
    member = await bot.get_chat_member(message.chat.id, message.from_user.id)
    return member.status in ("creator", "administrator")

async def is_dj(chat_id, user_id):
    if user_id in (await bot.get_chat_administrators(chat_id) if False else []):
        return True
    row = DB.execute("SELECT 1 FROM djs WHERE chat_id=? AND user_id=?", (chat_id, user_id)).fetchone()
    if row:
        return True
    try:
        member = await bot.get_chat_member(chat_id, user_id)
        return member.status in ("creator", "administrator")
    except Exception:
        return False

@dp.message(CommandStart())
async def start_handler(message: Message):
    me = await bot.get_me()
    await message.answer(WELCOME, reply_markup=main_keyboard(me.username), parse_mode="HTML")

@dp.message(Command("help"))
async def help_handler(message: Message):
    await message.answer(
        "💎 <b>دليل NOVA MUSIC</b>\\n\\n"
        "/play اسم الأغنية — البحث عن أغنية\\n"
        "/search اسم الأغنية — عرض نتائج يوتيوب\\n"
        "/queue — قائمة الانتظار\\n"
        "/skip — تخطي (بعد ربط مشغل المكالمات)\\n"
        "/fav — حفظ آخر أغنية اخترتها\\n"
        "/favs — المفضلة\\n"
        "/djadd — منح صلاحية DJ (رد على رسالة العضو)\\n"
        "/djremove — سحب صلاحية DJ (رد على رسالة العضو)\\n"
        "/ping — فحص البوت",
        parse_mode="HTML",
    )

@dp.message(Command("ping"))
async def ping_handler(message: Message):
    await message.answer("🏓 NOVA MUSIC متصل ويعمل.")

@dp.callback_query(F.data == "developer")
async def developer_handler(callback: CallbackQuery):
    await callback.answer()
    await callback.message.answer("👨‍💻 مطور NOVA MUSIC\\nمعلومات التواصل ستُضاف قريباً.")

@dp.callback_query(F.data == "private")
async def private_handler(callback: CallbackQuery):
    await callback.answer()
    await callback.message.answer(
        "🔐 <b>أوامر الإدارة</b>\\n"
        "/djadd و /djremove لإدارة صلاحيات DJ.\\n"
        "صلاحيات الإدارة متاحة لمشرفي المجموعة فقط.",
        parse_mode="HTML",
    )

@dp.message(Command("search"))
@dp.message(Command("play"))
async def search_handler(message: Message):
    now = time.monotonic()
    key = (message.chat.id, message.from_user.id)
    if now - last_request.get(key, 0) < 2:
        await message.answer("⏳ انتظر ثانيتين قبل طلب بحث جديد.")
        return
    last_request[key] = now
    query = (message.text or "").partition(" ")[2].strip()
    if not query:
        await message.answer("🎵 اكتب اسم الأغنية بعد الأمر، مثال:\\n/play اسم الأغنية")
        return
    status = await message.answer("🔎 عم دورلك على الأغنية...")
    try:
        tracks = await search_tracks(query)
        tracks = [t for t in tracks if t and (t.get("url") or t.get("webpage_url"))][:12]
        if not tracks:
            await status.edit_text("ما لقيت نتائج. جرّب اسم أغنية تاني.")
            return
        search_cache[message.chat.id] = tracks
        await status.edit_text(
            "🎧 <b>نتائج البحث</b>\\nاختار الأغنية لإضافتها إلى قائمة الانتظار:",
            reply_markup=track_keyboard(message.chat.id, tracks),
            parse_mode="HTML",
        )
    except Exception as exc:
        logger.exception("YouTube search failed")
        await status.edit_text("❌ تعذّر البحث حالياً. جرّب مرة تانية بعد قليل.")

@dp.callback_query(F.data.startswith("pick:"))
async def pick_track(callback: CallbackQuery):
    try:
        _, chat_id, index = callback.data.split(":")
        chat_id, index = int(chat_id), int(index)
        tracks = search_cache.get(chat_id, [])
        if not tracks or index >= len(tracks):
            await callback.answer("انتهت صلاحية النتائج. ابحث من جديد.", show_alert=True)
            return
        if not voice_calls:
            await callback.answer("محرك المكالمات غير متصل. تأكد من SESSION_STRING وبيانات API.", show_alert=True)
            return

        await callback.answer("عم جرّب أجهّز الأغنية 🎵")
        # Try the selected result first, then the remaining search results.
        # This automatically skips DRM-protected or unavailable YouTube videos.
        candidates = [tracks[index]] + [t for i, t in enumerate(tracks) if i != index]
        selected = None
        audio_url = None
        actual_duration = None
        failures = []
        for candidate in candidates:
            webpage_url = candidate.get("webpage_url") or candidate.get("url")
            if not webpage_url:
                continue
            if not webpage_url.startswith("http"):
                webpage_url = "https://www.youtube.com/watch?v=" + webpage_url
            try:
                resolved_url, resolved_duration = await asyncio.to_thread(resolve_audio_url, webpage_url)
                if resolved_url:
                    selected = (candidate, webpage_url)
                    audio_url = resolved_url
                    actual_duration = resolved_duration
                    break
            except Exception as exc:
                failures.append(str(exc)[:180])
                logger.warning("Skipping unavailable YouTube result %s: %s", webpage_url, exc)

        if not selected or not audio_url:
            logger.error("No playable result found. Tried %s candidates. Last errors: %s", len(candidates), failures[-3:])
            await callback.message.answer(
                "❌ ما لقيت نسخة قابلة للتشغيل من النتائج. جرّب بحث باسم الأغنية مع كلمة Audio."
            )
            return

        track, url = selected
        title = track.get("title") or "مقطع بدون عنوان"
        duration = actual_duration or track.get("duration")
        await voice_calls.play(chat_id, MediaStream(audio_url))
        DB.execute(
            "INSERT INTO queue(chat_id,title,webpage_url,duration,requested_by,requester_name) VALUES(?,?,?,?,?,?)",
            (chat_id, title, url, duration, callback.from_user.id, callback.from_user.full_name),
        )
        DB.execute(
            "INSERT OR IGNORE INTO favorites(user_id,title,webpage_url,duration) VALUES(?,?,?,?)",
            (callback.from_user.id, title, url, duration),
        )
        DB.commit()
        await callback.message.answer(
            f"▶️ <b>عم شغّل الأغنية داخل المكالمة</b>\\n🎵 {title}\\n⏱ {duration_text(duration)}",
            parse_mode="HTML",
        )
    except Exception:
        logger.exception("Voice playback failed")
        await callback.message.answer(
            "❌ تعذّر تشغيل الصوت. تأكد من وجود مكالمة صوتية مفتوحة وأن حساب الجلسة داخل المجموعة."
        )

@dp.message(Command("queue"))
async def queue_handler(message: Message):
    rows = DB.execute(
        "SELECT title,duration,requester_name FROM queue WHERE chat_id=? ORDER BY id LIMIT 20",
        (message.chat.id,),
    ).fetchall()
    if not rows:
        await message.answer("📜 قائمة الانتظار فارغة حالياً.")
        return
    lines = [f"{i}. {title} — {duration_text(duration)} · {name or 'مستخدم'}" for i,(title,duration,name) in enumerate(rows,1)]
    await message.answer("📜 <b>قائمة الانتظار</b>\\n" + "\\n".join(lines), parse_mode="HTML")

@dp.message(Command("fav"))
async def fav_handler(message: Message):
    row = DB.execute(
        "SELECT title,webpage_url,duration FROM queue WHERE chat_id=? ORDER BY id DESC LIMIT 1",
        (message.chat.id,),
    ).fetchone()
    if not row:
        await message.answer("ما في أغنية بالقائمة لتحفظها.")
        return
    DB.execute("INSERT OR IGNORE INTO favorites(user_id,title,webpage_url,duration) VALUES(?,?,?,?)", (message.from_user.id,*row))
    DB.commit()
    await message.answer("💜 انحفظت الأغنية بالمفضلة.")

@dp.message(Command("favs"))
async def favs_handler(message: Message):
    rows = DB.execute("SELECT title,webpage_url,duration FROM favorites WHERE user_id=? ORDER BY rowid DESC LIMIT 20", (message.from_user.id,)).fetchall()
    if not rows:
        await message.answer("💜 المفضلة فارغة. استخدم /fav لحفظ أغنية من القائمة.")
        return
    lines = [f"{i}. <a href=\"{url}\">{title}</a> — {duration_text(duration)}" for i,(title,url,duration) in enumerate(rows,1)]
    await message.answer("💜 <b>مفضلتك</b>\\n" + "\\n".join(lines), parse_mode="HTML", disable_web_page_preview=True)

@dp.message(Command("djadd"))
async def dj_add(message: Message):
    if message.chat.type == "private" or not await is_admin(message):
        await message.answer("⛔ هذا الأمر لمشرفي المجموعة فقط.")
        return
    if not message.reply_to_message:
        await message.answer("استخدم الأمر بالرد على رسالة العضو: /djadd")
        return
    uid = message.reply_to_message.from_user.id
    DB.execute("INSERT OR IGNORE INTO djs(chat_id,user_id) VALUES(?,?)", (message.chat.id,uid))
    DB.commit()
    await message.answer("👑 تم منح العضو صلاحية DJ.")

@dp.message(Command("djremove"))
async def dj_remove(message: Message):
    if message.chat.type == "private":
        await message.answer("ℹ️ استخدم هذا الأمر داخل المجموعة.")
        return
    if not message.reply_to_message:
        await message.answer("استخدم الأمر بالرد على رسالة العضو: /djremove")
        return
    uid = message.reply_to_message.from_user.id
    DB.execute("DELETE FROM djs WHERE chat_id=? AND user_id=?", (message.chat.id,uid))
    DB.commit()
    await message.answer("✅ تم سحب صلاحية DJ.")

@dp.message(Command("pause"))
async def pause_handler(message: Message):
    if not voice_calls:
        await message.answer("❌ محرك المكالمات غير متصل.")
        return
    try:
        await voice_calls.pause(message.chat.id)
        await message.answer("⏸️ تم إيقاف الموسيقى مؤقتاً.")
    except Exception:
        logger.exception("Pause failed")
        await message.answer("❌ ما في تشغيل حالي لإيقافه مؤقتاً.")

@dp.message(Command("resume"))
async def resume_handler(message: Message):
    if not voice_calls:
        await message.answer("❌ محرك المكالمات غير متصل.")
        return
    try:
        await voice_calls.resume(message.chat.id)
        await message.answer("▶️ رجعنا تشغيل الموسيقى.")
    except Exception:
        logger.exception("Resume failed")
        await message.answer("❌ ما في موسيقى متوقفة مؤقتاً.")

@dp.message(Command("stop"))
async def stop_handler(message: Message):
    if not voice_calls:
        await message.answer("❌ محرك المكالمات غير متصل.")
        return
    try:
        await voice_calls.leave_call(message.chat.id)
        await message.answer("⏹️ تم إيقاف الموسيقى والخروج من المكالمة.")
    except Exception:
        logger.exception("Stop failed")
        await message.answer("❌ ما في تشغيل حالي لإيقافه.")

@dp.message(Command("skip"))
async def skip_handler(message: Message):
    if not voice_calls:
        await message.answer("❌ محرك المكالمات غير متصل.")
        return
    try:
        await voice_calls.leave_call(message.chat.id)
        await message.answer("⏭️ تم إيقاف المقطع الحالي. اختار أغنية جديدة بـ /play.")
    except Exception:
        logger.exception("Skip failed")
        await message.answer("❌ ما في مقطع شغّال حالياً.")

@dp.message(F.text)
async def text_handler(message: Message):
    await message.answer("🎧 للبحث اكتب /play اسم الأغنية\\nأرسل /help لعرض كل الأوامر.")

async def main():
    global voice_client, voice_calls
    logger.info("Starting NOVA MUSIC bot")
    if API_ID and API_HASH and SESSION_STRING:
        try:
            voice_client = TelegramClient(StringSession(SESSION_STRING), int(API_ID), API_HASH)
            await voice_client.start()
            voice_calls = PyTgCalls(voice_client)
            await voice_calls.start()
            logger.info("Telegram voice engine started")
        except Exception:
            logger.exception("Could not start voice engine")
            voice_client = None
            voice_calls = None
    else:
        logger.warning("Voice engine disabled: API_ID, API_HASH and SESSION_STRING are required")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
