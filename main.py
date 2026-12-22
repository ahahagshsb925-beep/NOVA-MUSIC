import asyncio
import logging
import os

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("nova-music")

BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise RuntimeError("Missing BOT_TOKEN environment variable")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

main_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🎵 تشغيل"), KeyboardButton(text="🔎 بحث")],
        [KeyboardButton(text="📜 القائمة"), KeyboardButton(text="🎚️ التحكم")],
        [KeyboardButton(text="💜 المفضلة"), KeyboardButton(text="👑 DJ")],
        [KeyboardButton(text="⚙️ الإعدادات"), KeyboardButton(text="ℹ️ المساعدة")],
    ],
    resize_keyboard=True,
    input_field_placeholder="اختار من القائمة أو اكتب اسم أغنية…",
)

WELCOME = (
    "🌌 أهلاً بك في NOVA MUSIC\n"
    "━━━━━━━━━━━━━━━━━━\n"
    "🎧 موسيقاك… على مزاجك.\n\n"
    "اختر خدمة من الأزرار بالأسفل."
)

@dp.message(CommandStart())
async def start_handler(message: Message):
    await message.answer(WELCOME, reply_markup=main_keyboard)

@dp.message(Command("help"))
@dp.message(F.text == "ℹ️ المساعدة")
async def help_handler(message: Message):
    await message.answer(
        "💎 دليل NOVA MUSIC\n\n"
        "🎵 تشغيل — طلب تشغيل أغنية\n"
        "🔎 بحث — البحث عن أغنية\n"
        "📜 القائمة — قائمة الانتظار\n"
        "🎚️ التحكم — أدوات التحكم بالمشغل\n"
        "💜 المفضلة — أغانيك المحفوظة\n"
        "👑 DJ — صلاحيات وتحكم DJ\n\n"
        "بعض خدمات الموسيقى قيد البناء حالياً.",
        reply_markup=main_keyboard,
    )

@dp.message(Command("ping"))
async def ping_handler(message: Message):
    await message.answer("🏓 NOVA MUSIC متصل ويعمل.")

@dp.message(F.text)
async def menu_handler(message: Message):
    text = (message.text or "").strip()
    replies = {
        "🎵 تشغيل": "🎵 أرسل اسم الأغنية أو رابطها. محرك التشغيل الصوتي قيد التجهيز.",
        "🔎 بحث": "🔎 أرسل اسم الأغنية التي تريد البحث عنها. البحث الموسيقي قيد التجهيز.",
        "📜 القائمة": "📜 قائمة الانتظار ستظهر هنا بعد تشغيل محرك الموسيقى.",
        "🎚️ التحكم": "🎚️ لوحة التحكم الصوتي قيد التجهيز.",
        "💜 المفضلة": "💜 نظام المفضلة قيد التجهيز.",
        "👑 DJ": "👑 إدارة صلاحيات DJ قيد التجهيز.",
        "⚙️ الإعدادات": "⚙️ إعدادات NOVA MUSIC قيد التجهيز.",
    }
    if text in replies:
        await message.answer(replies[text], reply_markup=main_keyboard)
    elif text.startswith(("http://", "https://")):
        await message.answer(
            "🔗 وصلني الرابط. ربط مصادر الموسيقى قيد التجهيز.",
            reply_markup=main_keyboard,
        )
    else:
        await message.answer(
            "🎧 وصلني طلبك! استخدم زر «🎵 تشغيل» لطلب الموسيقى.",
            reply_markup=main_keyboard,
        )

async def main():
    logger.info("Starting NOVA MUSIC bot")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
