import asyncio
import logging
import os

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("nova-music")

BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise RuntimeError("Missing BOT_TOKEN environment variable")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

main_keyboard = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(text="🎵 تشغيل", callback_data="play"),
            InlineKeyboardButton(text="🔎 بحث", callback_data="search"),
        ],
        [
            InlineKeyboardButton(text="📜 القائمة", callback_data="queue"),
            InlineKeyboardButton(text="🎚️ التحكم", callback_data="controls"),
        ],
        [
            InlineKeyboardButton(text="💜 المفضلة", callback_data="favorites"),
            InlineKeyboardButton(text="👑 DJ", callback_data="dj"),
        ],
        [
            InlineKeyboardButton(text="⚙️ الإعدادات", callback_data="settings"),
            InlineKeyboardButton(text="ℹ️ المساعدة", callback_data="help"),
        ],
    ]
)

WELCOME = (
    "🌌 أهلاً بك في NOVA MUSIC\n"
    "━━━━━━━━━━━━━━━━━━\n"
    "🎧 موسيقاك… على مزاجك.\n\n"
    "اختر خدمة من لوحة التحكم:"
)

BUTTON_REPLIES = {
    "play": "🎵 أرسل اسم الأغنية أو رابطها. محرك التشغيل الصوتي قيد التجهيز.",
    "search": "🔎 أرسل اسم الأغنية التي تريد البحث عنها. البحث الموسيقي قيد التجهيز.",
    "queue": "📜 قائمة الانتظار ستظهر هنا بعد تشغيل محرك الموسيقى.",
    "controls": "🎚️ لوحة التحكم الصوتي قيد التجهيز.",
    "favorites": "💜 نظام المفضلة قيد التجهيز.",
    "dj": "👑 إدارة صلاحيات DJ قيد التجهيز.",
    "settings": "⚙️ إعدادات NOVA MUSIC قيد التجهيز.",
    "help": (
        "💎 دليل NOVA MUSIC\n\n"
        "🎵 تشغيل — طلب تشغيل أغنية\n"
        "🔎 بحث — البحث عن أغنية\n"
        "📜 القائمة — قائمة الانتظار\n"
        "🎚️ التحكم — أدوات التحكم بالمشغل\n"
        "💜 المفضلة — أغانيك المحفوظة\n"
        "👑 DJ — صلاحيات وتحكم DJ\n\n"
        "بعض خدمات الموسيقى قيد البناء حالياً."
    ),
}

@dp.message(CommandStart())
async def start_handler(message: Message):
    await message.answer(WELCOME, reply_markup=main_keyboard)

@dp.message(Command("help"))
async def help_handler(message: Message):
    await message.answer(BUTTON_REPLIES["help"], reply_markup=main_keyboard)

@dp.message(Command("ping"))
async def ping_handler(message: Message):
    await message.answer("🏓 NOVA MUSIC متصل ويعمل.")

@dp.callback_query(F.data.in_(BUTTON_REPLIES.keys()))
async def menu_callback(callback: CallbackQuery):
    await callback.answer()
    await callback.message.answer(
        BUTTON_REPLIES[callback.data],
        reply_markup=main_keyboard,
    )

@dp.message(F.text)
async def text_handler(message: Message):
    text = (message.text or "").strip()
    if text.startswith(("http://", "https://")):
        reply = "🔗 وصلني الرابط. ربط مصادر الموسيقى قيد التجهيز."
    else:
        reply = "🎧 وصلني طلبك! اختر «🎵 تشغيل» من لوحة التحكم."
    await message.answer(reply, reply_markup=main_keyboard)

async def main():
    logger.info("Starting NOVA MUSIC bot")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
