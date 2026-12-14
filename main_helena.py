# -*- coding: utf-8 -*-
"""
ربات فالگیر هلنا - نسخه اصلاح‌شده
مراحل: ۲۴ کارت ← ۱۲ رنگ ← مکث ۱۰ ثانیه‌ای ← ۶ قلب ← نمایش فال
نیازمندی: spluspy==2.2.12
توکن GitHub Secret: SOROUSH_BOT_TOKEN
فایل بانک فال‌ها: main_fortune.py (در همان پوشه)
"""

import os
import re
import asyncio
import logging
from typing import Dict, Any

from spluspy import Robot, ReplyKeyboardBuilder
from main_fortune import get_fortune

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)
log = logging.getLogger("helena")

TOKEN = os.getenv("SOROUSH_BOT_TOKEN", "").strip()
if not TOKEN:
    raise RuntimeError("متغیر SOROUSH_BOT_TOKEN در GitHub Secrets تنظیم نشده است.")

bot = Robot(TOKEN)

# منوی دائمی پایین صفحه
MENU_LABELS = [
    "🔮 شروع فال",
    "💗 فال جدید",
    "🌙 راهنمای هلنا",
    "✨ درباره هلنا",
]

def build_menu():
    keyboard = ReplyKeyboardBuilder(resize_keyboard=True, is_persistent=True)
    for label in MENU_LABELS:
        keyboard.add_button(label)
    keyboard.adjust(2)
    return keyboard.as_markup()

MENU = build_menu()

# ۲۴ کارت مرحله اول
CARDS = [
    "ماه‌نشان", "آینه‌ی راز", "شاه‌کلید", "ققنوس سپید",
    "باغ پنهان", "ستاره‌ی قطبی", "ساعت شنی", "پرنده‌ی زرین",
    "دروازه‌ی مه", "چراغ دریا", "تاج بلورین", "گل نیلوفری",
    "ماه‌گرفتگی", "رودخانه‌ی نقره‌ای", "گنجشک آبی", "قصر ابرها",
    "شمع بنفش", "قطب‌نمای عشق", "چشمه‌ی روشن", "بادبادک طلایی",
    "کلید زمردی", "پروانه‌ی شب", "پل رنگین‌کمان", "ستاره‌ی دنباله‌دار",
]

# ۱۲ رنگ مرحله دوم
COLORS = [
    "بنفش", "آبی آسمانی", "سبز زمردی", "صورتی",
    "طلایی", "نقره‌ای", "قرمز یاقوتی", "سفید مرواریدی",
    "فیروزه‌ای", "ارغوانی", "نارنجی کهربایی", "مشکی",
]

# ۶ قلب مرحله سوم
HEARTS = [
    "قلب یاقوتی ❤️",
    "قلب ماه‌نشان 💜",
    "قلب زمردی 💚",
    "قلب اقیانوسی 💙",
    "قلب طلایی 💛",
    "قلب سپید 🤍",
]

# وضعیت مستقل هر کاربر
SESSIONS: Dict[str, Dict[str, Any]] = {}

DIGIT_MAP = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")

def normalize_digits(value: str) -> str:
    return (value or "").translate(DIGIT_MAP).strip()

def get_number(value: str):
    match = re.search(r"(?<!\d)\d{1,2}(?!\d)", normalize_digits(value))
    return int(match.group()) if match else None

def numbered(items):
    return "\n".join(f"{i}. {name}" for i, name in enumerate(items, 1))

def get_text(event):
    message = getattr(event, "message", None)
    value = getattr(message, "message", None) if message is not None else None
    if value is None:
        value = getattr(event, "text", "")
    return str(value or "").strip()

def get_user_id(event):
    message = getattr(event, "message", None)
    for obj, attr in (
        (event, "sender_id"),
        (event, "user_id"),
        (message, "sender_id"),
        (message, "author_id"),
        (event, "chat_id"),
    ):
        if obj is not None:
            value = getattr(obj, attr, None)
            if value is not None:
                return str(value)
    chat = getattr(event, "chat", None)
    value = getattr(chat, "id", None) if chat is not None else None
    return str(value if value is not None else "unknown-user")

async def send_text(client, event, text, with_menu=False):
    """ارسال پیام؛ در صورت امکان منوی دائمی را نیز ضمیمه می‌کند."""
    if with_menu:
        chat = getattr(event, "chat", None)
        chat_id = getattr(chat, "id", None) if chat is not None else None
        if chat_id is None:
            chat_id = getattr(event, "chat_id", None)
        if chat_id is not None:
            try:
                await client.send_message(
                    chat_id=chat_id,
                    text=text,
                    reply_markup=MENU
                )
                return
            except Exception:
                log.exception("ارسال پیام همراه منو ناموفق بود؛ ارسال متن ساده انجام می‌شود.")
    try:
        await event.reply(text)
    except Exception:
        log.exception("ارسال پیام با event.reply ناموفق بود.")
        raise

def intro_and_cards():
    # نکته اصلی رفع اشکال: فهرست کارت‌ها در همان پیام معرفی مرحله اول قرار دارد.
    return (
        "🕯️ **مرحله‌ی اول | انتخاب کارت**\n\n"
        "۲۴ کارت پیش روی توست...\n"
        "زیاد فکر نکن؛ کارتی رو انتخاب کن که اول از همه توجهت رو جلب می‌کنه. 🌙\n\n"
        "✨ **کارت‌ها:**\n"
        f"{numbered(CARDS)}\n\n"
        "عدد کارت موردنظرت رو بفرست (۱ تا ۲۴)."
    )

def start_reading(user_id):
    SESSIONS[user_id] = {"step": "card"}
    return intro_and_cards()

def is_start(text):
    t = (text or "").strip().lower()
    return (
        t in MENU_LABELS
        or "شروع فال" in t
        or "فال جدید" in t
        or t in ("فال", "فال بگیر", "/start", "/fortune", "fortune")
    )

WELCOME = (
    "🔮 سلام! من هلنا هستم؛ راهنمای کوچولوی رازهای تو. 🌙\n\n"
    "برای شروع، «🔮 شروع فال» یا «💗 فال جدید» رو بزن."
)

HELP = (
    "🌙 **راهنمای هلنا**\n\n"
    "۱) ۲۴ کارت نمایش داده می‌شود؛ یک شماره از ۱ تا ۲۴ بفرست.\n"
    "۲) از بین ۱۲ رنگ، یک شماره از ۱ تا ۱۲ انتخاب کن.\n"
    "۳) بعد از مکث کوتاه، از بین ۶ قلب یک شماره از ۱ تا ۶ بفرست.\n"
    "۴) هلنا فال تو رو نمایش می‌ده.\n\n"
    "برای شروع دوباره، «فال جدید» رو بزن."
)

ABOUT = (
    "✨ من هلنا هستم؛ یک فالگیر فانتزی و بازیگوش.\n"
    "با انتخاب کارت، رنگ و قلب، یک فال تصادفی برات باز می‌کنم. 🕯️"
)

@bot.on_message()
async def handle_message(client, event):
    try:
        text = get_text(event)
        user_id = get_user_id(event)
        if not text:
            return

        lowered = text.lower()

        if lowered in ("/start", "سلام", "سلام هلنا", "منو", "خانه", "منوی اصلی"):
            await send_text(client, event, WELCOME, with_menu=True)
            return

        if "راهنما" in text:
            await send_text(client, event, HELP, with_menu=True)
            return

        if "درباره هلنا" in text:
            await send_text(client, event, ABOUT, with_menu=True)
            return

        if is_start(text):
            reply = start_reading(user_id)
            await send_text(client, event, reply)
            return

        session = SESSIONS.get(user_id)
        if not session:
            await send_text(
                client, event,
                "🌙 هنوز فالی شروع نکردیم! برای دیدن کارت‌ها «🔮 شروع فال» رو بزن.",
                with_menu=True
            )
            return

        number = get_number(text)
        step = session.get("step")

        if step == "card":
            if number is None or not 1 <= number <= 24:
                await send_text(client, event, "🕯️ لطفاً فقط یک شماره از ۱ تا ۲۴ بفرست.")
                return
            session["card"] = CARDS[number - 1]
            session["step"] = "color"
            await send_text(
                client, event,
                f"🌙 کارت **{session['card']}** انتخاب شد!\n\n"
                "حالا رنگی رو انتخاب کن که بیشتر به دلت می‌شینه:\n\n"
                f"{numbered(COLORS)}\n\n"
                "شماره‌ای از ۱ تا ۱۲ بفرست."
            )
            return

        if step == "color":
            if number is None or not 1 <= number <= 12:
                await send_text(client, event, "🎨 لطفاً فقط یک شماره از ۱ تا ۱۲ بفرست.")
                return
            session["color"] = COLORS[number - 1]
            session["step"] = "waiting"
            await send_text(
                client, event,
                f"🎨 رنگ **{session['color']}** انتخاب شد!\n\n"
                "🕯️ شمع‌های هلنا روشن شدن... ده ثانیه صبر کن تا قلب‌ها آماده بشن."
            )
            await asyncio.sleep(10)

            # اگر کاربر در این فاصله فال تازه‌ای شروع کرده باشد، پیام قدیمی ادامه پیدا نکند.
            if SESSIONS.get(user_id) is not session or session.get("step") != "waiting":
                return

            session["step"] = "heart"
            await send_text(
                client, event,
                "💗 **مرحله‌ی سوم | انتخاب قلب**\n\n"
                "حالا یکی از این ۶ قلب رو انتخاب کن:\n\n"
                f"{numbered(HEARTS)}\n\n"
                "شماره‌ای از ۱ تا ۶ بفرست."
            )
            return

        if step == "waiting":
            await send_text(client, event, "🕯️ کمی صبر کن؛ قلب‌ها هنوز آماده نشدن...")
            return

        if step == "heart":
            if number is None or not 1 <= number <= 6:
                await send_text(client, event, "💗 لطفاً فقط یک شماره از ۱ تا ۶ بفرست.")
                return

            session["heart"] = HEARTS[number - 1]
            try:
                fortune = get_fortune(user_id)
                if not fortune:
                    fortune = "ستاره‌ها فعلاً ساکتن؛ کمی بعد دوباره امتحان کن. 🌙"
            except Exception:
                log.exception("خواندن فال از main_fortune.py ناموفق بود.")
                await send_text(
                    client, event,
                    "⚠️ هلنا نتونست بانک فال‌ها رو بخونه. فایل main_fortune.py رو بررسی کن."
                )
                return

            result = (
                "🔮 **فال هلنا برای تو**\n\n"
                f"🃏 کارت: {session['card']}\n"
                f"🎨 رنگ: {session['color']}\n"
                f"💗 قلب: {session['heart']}\n\n"
                "━━━━━━━━━━━━━━\n"
                f"{fortune}\n"
                "━━━━━━━━━━━━━━\n\n"
                "✨ برای گرفتن فال تازه، «💗 فال جدید» رو بزن."
            )
            SESSIONS.pop(user_id, None)
            await send_text(client, event, result, with_menu=True)
            return

        SESSIONS.pop(user_id, None)
        await send_text(client, event, start_reading(user_id))

    except Exception:
        log.exception("خطای مدیریت پیام هلنا")
        try:
            await event.reply("⚠️ هلنا به مشکل خورد. لطفاً دوباره «فال جدید» رو بزن.")
        except Exception:
            log.exception("ارسال پیام خطا هم ناموفق بود.")

if __name__ == "__main__":
    log.info("Helena fortune bot is starting...")
    bot.run()
