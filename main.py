# -*- coding: utf-8 -*-
"""
HELENA | ربات فال‌گیر سروش‌پلاس
نسخه مستقل و شیک با انتخاب مرحله‌ای:
۲۴ کارت رازآلود ← ۱۲ رنگ ← مکث ۱۰ ثانیه‌ای ← ۶ قلب ← فال تصادفی

بانک کامل ۳۰۰۰ روایت داخل همین فایل قرار دارد؛ فایل جداگانه لازم نیست.
نسخه موردنیاز: spluspy==2.2.12
توکن GitHub Secret: SOROUSH_BOT_TOKEN
"""

import os
import re
import asyncio
import logging
import random

from spluspy import Robot, filters, Button

# -------------------- تنظیمات پایه --------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | HELENA | %(levelname)s | %(message)s"
)
log = logging.getLogger("helena")

TOKEN = os.environ.get("SOROUSH_BOT_TOKEN", "").strip()
if not TOKEN:
    raise RuntimeError(
        "توکن پیدا نشد. در GitHub > Settings > Secrets and variables > Actions "
        "یک Secret با نام SOROUSH_BOT_TOKEN بساز."
    )

bot = Robot(TOKEN)

# هر گفت‌وگو روند مستقل خودش را دارد.
user_sessions = {}

# -------------------- هویت و متن‌های هلنا --------------------

WELCOME = """🌙✨ به دنیای هلنا خوش اومدی...

من هلنا هستم؛ نگهبان قصه‌های کوچک، نشانه‌های رنگی و رازهای خیال‌انگیز. 🕯️

اینجا قرار نیست آینده‌ات را قطعی پیش‌بینی کنیم؛
فقط یک فال نمادین و داستانی می‌گیریم تا چند دقیقه از روزمرگی فاصله بگیری. 🤍

برای شروع، دکمه‌ی «🔮 شروع فال» رو لمس کن."""

ABOUT = """🪞 درباره‌ی هلنا

هلنا یک فال‌گیر داستانی و خیال‌پردازه؛
با ۳۰۰۰ روایت متنوع در موضوعاتی مثل:
♡ عشق و احساس
♡ خانواده و دوستی
♡ درس و پیشرفت
♡ کار و پول
♡ سفر و تغییر
♡ رازها و اتفاقات

هر بار یک مسیر تازه انتخاب می‌کنی و یک روایت متفاوت دریافت می‌کنی.

یادت باشه: فال‌ها سرگرمی و فرصتی برای تأمل‌اند، نه پیش‌گویی قطعی یا مبنای تصمیم‌های مهم. 🌿"""

HELP = """🌙 راهنمای کوچک هلنا

۱) روی «🔮 شروع فال» بزن.
۲) یکی از ۲۴ کارت رازآلود رو انتخاب کن.
۳) از بین ۱۲ رنگ، رنگی که دوست داری بردار.
۴) ده ثانیه به یک فکر خوب و آرامش‌بخش فرصت بده.
۵) یکی از ۶ قلب رو انتخاب کن.
۶) هلنا روایت مخصوص این نوبت رو برات باز می‌کنه. ✨

برای فال تازه، هر زمان خواستی «💗 فال جدید» رو بزن."""

# -------------------- کیبورد دائمی --------------------

def make_button(label):
    return Button.text(
        label,
        resize=True,
        single_use=False,
        persistent=True,
        placeholder="یک انتخاب برای هلنا داشته باش 🌙"
    )

def make_keyboard(labels, columns=4, include_main=True):
    rows = []
    for i in range(0, len(labels), columns):
        rows.append([make_button(x) for x in labels[i:i + columns]])
    if include_main:
        rows.extend(MAIN_ROWS)
    # در SplusPy سازنده روی خود Client/Robot قرار دارد، نه روی Button.
    return bot.build_reply_markup(rows)

MAIN_ROWS = [
    [make_button("🔮 شروع فال"), make_button("💗 فال جدید")],
    [make_button("🌙 راهنمای ربات"), make_button("✨ درباره هلنا")],
    [make_button("🏠 خانه")]
]
MAIN_KEYBOARD = bot.build_reply_markup(MAIN_ROWS)

# -------------------- کارت‌ها، رنگ‌ها و قلب‌ها --------------------

CARDS = [
    "ماه‌نشان", "آینه‌ی راز", "شاه‌کلید", "ققنوس سپید",
    "باغ پنهان", "ستاره‌ی قطبی", "ساعت شنی", "پرنده‌ی زرین",
    "دروازه‌ی مه", "چراغ دریا", "تاج بلورین", "گل نیلوفر",
    "کتاب خاموش", "قطره‌ی باران", "قصر ابرها", "نقاب نقره‌ای",
    "فانوس دوردست", "صدف آبی", "شاخه‌ی زیتون", "پل سپیده",
    "گنجشک طلایی", "رودخانه‌ی آینه", "کلید فیروزه‌ای", "شمع بنفش"
]

COLORS = [
    "۱. یاقوتی ❤️", "۲. آبی آسمانی 🩵", "۳. بنفش 💜",
    "۴. سبز زمردی 💚", "۵. طلایی 💛", "۶. نقره‌ای 🤍",
    "۷. صورتی 🌸", "۸. فیروزه‌ای 🩵", "۹. نارنجی 🧡",
    "۱۰. سرمه‌ای 💙", "۱۱. یاسی 🪻", "۱۲. سفید 🕊️"
]

HEARTS = [
    "۱. قلب سپیده 🤍", "۲. قلب ماه 🌙", "۳. قلب شکوفه 🌸",
    "۴. قلب ستاره ⭐", "۵. قلب دریا 🌊", "۶. قلب آتشین ❤️"
]

CARD_KEYBOARD = make_keyboard(CARDS, columns=4)
COLOR_KEYBOARD = make_keyboard(COLORS, columns=4)
HEART_KEYBOARD = make_keyboard(HEARTS, columns=3)

CARD_LOOKUP = {x.casefold(): x for x in CARDS}
COLOR_LOOKUP = {x.casefold(): x for x in COLORS}
HEART_LOOKUP = {x.casefold(): x for x in HEARTS}

def normalize(value):
    value = str(value or "").strip().lower()
    value = value.replace("ي", "ی").replace("ك", "ک")
    value = value.replace("\u200c", " ").replace("‌", " ")
    value = re.sub(r"\s+", " ", value)
    return value

def clear_session(chat_id):
    user_sessions.pop(chat_id, None)

def start_reading(chat_id):
    user_sessions[chat_id] = {
        "stage": "card",
        "card": None,
        "color": None,
        "round": random.randrange(10**9)
    }
    return (
        "🕯️ **مرحله‌ی اول | انتخاب کارت**\n\n"
        "۲۴ کارت پیش روی توست...\n"
        "زیاد فکر نکن؛ کارتی رو انتخاب کن که اول از همه توجهت رو جلب می‌کنه. 🌙"
    ), CARD_KEYBOARD

def get_event_text(event):
    """Read text from documented SplusPy event/message fields."""
    msg = getattr(event, "message", None)
    candidates = [
        getattr(event, "text", None),
        getattr(event, "raw_text", None),
        getattr(msg, "message", None),
        getattr(msg, "text", None),
        getattr(msg, "raw_text", None),
    ]
    for value in candidates:
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def get_chat_id(event):
    """Use SplusPy's documented chat_id first, then compatible fallbacks."""
    value = getattr(event, "chat_id", None)
    if value is not None:
        return value
    message = getattr(event, "message", None)
    value = getattr(message, "chat_id", None)
    if value is not None:
        return value
    for obj in (event, message):
        chat = getattr(obj, "chat", None) if obj is not None else None
        value = getattr(chat, "id", None)
        if value is not None:
            return value
    return None


async def safe_reply(event, text, buttons=None):
    """Never let a keyboard-format error suppress the text response."""
    if buttons is not None:
        try:
            return await event.reply(text, buttons=buttons)
        except Exception as exc:
            log.exception(
                "ارسال کیبورد ناموفق بود | keyboard_type=%s | error=%r؛ "
                "پاسخ متنی بدون کیبورد ارسال می‌شود",
                type(buttons).__name__, exc
            )
    return await event.reply(text)


def get_selected(mapping, message):
    key = normalize(message)
    for original in mapping:
        if normalize(original) == key:
            return original
    return None

def fortune_intro(session):
    return (
        "🌙✨ **روایت هلنا برای تو**\n"
        "━━━━━━━━━━━━━━\n"
        f"🪞 کارت: {session['card']}\n"
        f"🎨 رنگ: {session['color']}\n"
        f"💗 انتخاب نهایی: {session['heart']}\n"
        "━━━━━━━━━━━━━━\n\n"
    )

# -------------------- پردازش پیام‌ها --------------------

@bot.on_message()
async def helena_handler(client, event):
    try:
        message = get_event_text(event)
        chat_id = get_chat_id(event)
        log.info("پیام ورودی دریافت شد | chat_id=%r | text=%r", chat_id, message[:120])
        if not message:
            log.info("رویداد بدون متن بود؛ نادیده گرفته شد.")
            return
        if chat_id is None:
            log.error("متن دریافت شد اما event.chat_id موجود نیست؛ ساختار رویداد: %s", type(event).__name__)
            return

        msg = normalize(message)
        session = user_sessions.get(chat_id)

        # فرمان‌های منو همیشه اولویت دارند.
        if msg in ("/start", "شروع", "سلام", "خانه", "🏠 خانه"):
            clear_session(chat_id)
            await safe_reply(event, WELCOME, buttons=MAIN_KEYBOARD)
            return

        if msg in ("🔮 شروع فال", "شروع فال", "فال بگیر", "شروع"):
            text, keyboard = start_reading(chat_id)
            await safe_reply(event, text, buttons=keyboard)
            return

        if msg in ("💗 فال جدید", "فال جدید", "دوباره فال بگیر"):
            text, keyboard = start_reading(chat_id)
            await safe_reply(event, 
                "✨ یک صفحه‌ی تازه باز شد؛ این بار انتخاب‌ها با توست.\n\n" + text,
                buttons=keyboard
            )
            return

        if msg in ("🌙 راهنمای ربات", "راهنما", "راهنمای ربات"):
            await safe_reply(event, HELP, buttons=MAIN_KEYBOARD)
            return

        if msg in ("✨ درباره هلنا", "درباره هلنا", "درباره"):
            await safe_reply(event, ABOUT, buttons=MAIN_KEYBOARD)
            return

        # اگر کاربر وسط کار متن نامرتبط فرستاد، مسیرش حفظ می‌شود.
        if not session:
            await safe_reply(event, 
                "🌙 من آماده‌ام؛ برای باز کردن کارت‌ها «🔮 شروع فال» رو انتخاب کن.",
                buttons=MAIN_KEYBOARD
            )
            return

        stage = session.get("stage")

        if stage == "card":
            chosen = get_selected(CARD_LOOKUP, message)
            if not chosen:
                await safe_reply(event, 
                    "🪞 یکی از ۲۴ کارت روی صفحه رو انتخاب کن تا درِ قصه باز بشه.",
                    buttons=CARD_KEYBOARD
                )
                return

            session["card"] = chosen
            session["stage"] = "color"
            await safe_reply(event, 
                f"🪞 کارت **{chosen}** انتخاب شد.\n\n"
                "🎨 **مرحله‌ی دوم | انتخاب رنگ**\n"
                "حالا از بین این ۱۲ رنگ، رنگی رو بردار که بیشتر دوستش داری.",
                buttons=COLOR_KEYBOARD
            )
            return

        if stage == "color":
            chosen = get_selected(COLOR_LOOKUP, message)
            if not chosen:
                await safe_reply(event, 
                    "🎨 یکی از ۱۲ رنگ رو با زدن دکمه‌اش انتخاب کن.",
                    buttons=COLOR_KEYBOARD
                )
                return

            session["color"] = chosen
            session["stage"] = "pause"
            round_id = session["round"]

            await safe_reply(event, 
                "🕯️ رنگت ثبت شد...\n\n"
                "حالا ده ثانیه مکث کن.\n"
                "یک فکر خوب، یک آرزوی قشنگ یا فقط یک نفس آرام...\n"
                "قرار نیست چیزی رو به زور تغییر بدی؛ همین لحظه برای خودت باش. 🤍"
            )

            await asyncio.sleep(10)

            # اگر کاربر در این فاصله فال تازه‌ای شروع کرده باشد، پیام قدیمی ادامه پیدا نکند.
            current = user_sessions.get(chat_id)
            if not current or current.get("round") != round_id:
                return

            current["stage"] = "heart"
            await safe_reply(event, 
                "💗 **مرحله‌ی سوم | انتخاب قلب**\n\n"
                "شش قلب باقی مونده...\n"
                "یکی رو انتخاب کن تا روایت هلنا آشکار بشه. ✨",
                buttons=HEART_KEYBOARD
            )
            return

        if stage == "pause":
            await safe_reply(event, 
                "🕯️ چند لحظه‌ی کوتاه برای خودت وقت بذار؛ بعد از مکث، قلبت رو انتخاب کن. 🤍"
            )
            return

        if stage == "heart":
            chosen = get_selected(HEART_LOOKUP, message)
            if not chosen:
                await safe_reply(event, 
                    "💗 یکی از شش قلب رو انتخاب کن؛ فقط یک انتخاب دیگه مونده.",
                    buttons=HEART_KEYBOARD
                )
                return

            session["heart"] = chosen
            session["stage"] = "done"

            # بانک برای هر کاربر فال تکراری نمی‌دهد تا وقتی همه‌ی فال‌ها مصرف شوند.
            reading = get_fortune(str(chat_id))
            final_text = fortune_intro(session) + reading
            await safe_reply(event, final_text, buttons=MAIN_KEYBOARD)
            clear_session(chat_id)
            return

        if stage == "done":
            await safe_reply(event, 
                "✨ این فال کامل شد. اگر دوست داری یک روایت تازه داشته باشی، «💗 فال جدید» رو بزن.",
                buttons=MAIN_KEYBOARD
            )
            return

        clear_session(chat_id)
        await safe_reply(event, 
            "🌙 مسیر انتخاب‌ها از نو باز شد. «🔮 شروع فال» رو بزن.",
            buttons=MAIN_KEYBOARD
        )

    except Exception:
        log.exception("خطا در پردازش پیام هلنا")
        try:
            await safe_reply(
                event,
                "🌙 یک خطا در پردازش پیام رخ داد. لطفاً دوباره پیام بده.",
            )
        except Exception:
            log.exception("ارسال پیام خطا هم ناموفق بود")

# بانک فال‌ها در فایل جداگانه نگهداری می‌شود.
from main_fortune import get_fortune, get_fortune_count, get_categories

if __name__ == "__main__":
    log.info("هلنا روشن شد | تعداد روایت‌ها: %s", get_fortune_count())
    log.info("دسته‌های فال: %s", "، ".join(get_categories()))
    bot.run()
