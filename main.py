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

WELCOME = (
    "🌌 <b>أهلاً بك في NOVA MUSIC</b>\n\n"
    "🎧 موسيقاك… على مزاجك.\n"
    "━━━━━━━━━━━━━━━━━━\n"
    "🎵 شغّل الأغاني واستمتع بالموسيقى مع أصدقائك.\n"
    "➕ أضف البوت إلى مجموعتك أو قناتك للبدء."
)

async def build_main_keyboard():
    me = await bot.get_me()
    username = me.username
    group_url = f"https://t.me/{username}?startgroup=true"
    channel_url = f"https://t.me/{username}?startchannel=true&admin=post_messages"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="➕ أضف لمجموعة", url=group_url, style="primary"),
                InlineKeyboardButton(text="➕ أضف لقناة", url=channel_url, style="primary"),
            ],
            [
                InlineKeyboardButton(text="👨‍💻 مطور البوت", callback_data="developer"),
                InlineKeyboardButton(text="🔐 الأوامر الخاصة", callback_data="private"),
            ],
            [
                InlineKeyboardButton(text="🤖 لتنصيب بوت مماثل", callback_data="install"),
            ],
        ]
    )

@dp.message(CommandStart())
async def start_handler(message: Message):
    keyboard = await build_main_keyboard()
    await message.answer(WELCOME, reply_markup=keyboard, parse_mode="HTML")

@dp.message(Command("help"))
async def help_handler(message: Message):
    await message.answer(
        "💎 <b>أوامر NOVA MUSIC</b>\n\n"
        "/start — القائمة الرئيسية\n"
        "/play — تشغيل أغنية (قيد التجهيز)\n"
        "/help — المساعدة\n"
        "/ping — فحص حالة البوت",
        parse_mode="HTML",
    )

@dp.message(Command("ping"))
async def ping_handler(message: Message):
    await message.answer("🏓 NOVA MUSIC متصل ويعمل.")

@dp.callback_query(F.data == "developer")
async def developer_handler(callback: CallbackQuery):
    await callback.answer()
    await callback.message.answer("👨‍💻 مطور NOVA MUSIC\nمعلومات التواصل مع المطور ستُضاف قريباً.")

@dp.callback_query(F.data == "private")
async def private_handler(callback: CallbackQuery):
    await callback.answer()
    await callback.message.answer(
        "🔐 الأوامر الخاصة\n"
        "ستتوفر هنا أوامر الإدارة وDJ بعد اكتمال نظام الصلاحيات."
    )

@dp.callback_query(F.data == "install")
async def install_handler(callback: CallbackQuery):
    await callback.answer()
    await callback.message.answer(
        "🤖 تنصيب بوت مماثل\n"
        "خدمة إنشاء نسخة خاصة من NOVA MUSIC قيد التجهيز."
    )

@dp.message(F.text)
async def text_handler(message: Message):
    await message.answer(
        "🎧 لعرض القائمة الرئيسية أرسل /start\n"
        "للمساعدة أرسل /help."
    )

async def main():
    logger.info("Starting NOVA MUSIC bot")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
