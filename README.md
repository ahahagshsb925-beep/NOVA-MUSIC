# NOVA MUSIC 🎧

بوت موسيقى تيليجرام بواجهة عربية، مع بحث YouTube عبر yt-dlp وتشغيل صوت المكالمة عبر PyTgCalls/Telethon.

## المتطلبات

- `BOT_TOKEN`: توكن بوت BotFather.
- `API_ID` و`API_HASH`: بيانات تطبيق Telegram من my.telegram.org.
- `SESSION_STRING`: جلسة حساب Telegram المساعد (حساب مستخدم عادي)، تحفظ بسرية داخل Railway Variables فقط.

## التشغيل محلياً

1. ثبّت FFmpeg على النظام.
2. ثبّت الحزم: `pip install -r requirements.txt`
3. أضف متغيرات البيئة المطلوبة من `.env.example`.
4. شغّل: `python main.py`

## Railway

اربط مستودع GitHub بخدمة Worker، وأضف المتغيرات الأربعة أعلاه في Variables. يستخدم `Dockerfile` لتثبيت FFmpeg والحزم تلقائياً.

## ملاحظات

- يجب أن تكون مكالمة المجموعة الصوتية/الفيديو الجماعية مفتوحة، وأن يكون الحساب المساعد عضواً فيها أو لديه صلاحية الانضمام.
- البحث يعتمد على yt-dlp ولا يحتاج YouTube Data API Key مدفوعاً. قد تتغير إمكانية الوصول إلى بعض نتائج YouTube بحسب قيود YouTube على الخوادم.
- لا تضع `SESSION_STRING` أو `BOT_TOKEN` في GitHub أو تشاركهما مع أي شخص.
