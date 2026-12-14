# -*- coding: utf-8 -*-
"""
HELENA Telegram adapter.
Uses the same main_fortune.py and tarot_cards.py as the Soroush Plus bot.
Required secret: TELEGRAM_BOT_TOKEN
"""
import asyncio
import logging
import os
import re
from pathlib import Path

from telegram import ReplyKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from main_fortune import get_fortune
from tarot_cards import get_card_image_path, validate_card_images

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
log = logging.getLogger("helena.telegram")

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
if not TOKEN:
    raise RuntimeError(
        "TELEGRAM_BOT_TOKEN is missing. Add it in GitHub Actions Secrets."
    )

MENU = [
    ["🔮 شروع فال", "💗 فال جدید"],
    ["🌙 راهنمای هلنا", "✨ درباره هلنا"],
]
MENU_MARKUP = ReplyKeyboardMarkup(
    MENU, resize_keyboard=True, is_persistent=True
)

CARDS = [
    "ماه‌نشان", "آینه‌ی راز", "شاه‌کلید", "ققنوس سپید",
    "باغ پنهان", "ستاره‌ی قطبی", "ساعت شنی", "پرنده‌ی زرین",
    "دروازه‌ی مه", "چراغ دریا", "تاج بلورین", "گل نیلوفری",
    "ماه‌گرفتگی", "رودخانه‌ی نقره‌ای", "گنجشک آبی", "قصر ابرها",
    "شمع بنفش", "قطب‌نمای عشق", "چشمه‌ی روشن", "بادبادک طلایی",
    "کلید زمردی", "پروانه‌ی شب", "پل رنگین‌کمان", "ستاره‌ی دنباله‌دار",
]
COLOR_NAMES = [
    "بنفش", "آبی آسمانی", "سبز زمردی", "صورتی",
    "طلایی", "نقره‌ای", "قرمز یاقوتی", "سفید مرواریدی",
    "فیروزه‌ای", "ارغوانی", "نارنجی کهربایی", "مشکی",
]
COLOR_LABELS = [
    "💜 بنفش", "🩵 آبی آسمانی", "💚 سبز زمردی", "🩷 صورتی",
    "💛 طلایی", "🩶 نقره‌ای", "❤️ قرمز یاقوتی", "🤍 سفید مرواریدی",
    "🩵 فیروزه‌ای", "💟 ارغوانی", "🧡 نارنجی کهربایی", "🖤 مشکی",
]
HEARTS = [
    "قلب یاقوتی ❤️", "قلب ماه‌نشان 💜", "قلب زمردی 💚",
    "قلب اقیانوسی 💙", "قلب طلایی 💛", "قلب سپید 🤍",
]
SESSIONS = {}
DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")

WELCOME = (
    "🔮 سلام! من هلنا هستم؛ راهنمای فانتزی رازهای تو. 🌙\n\n"
    "برای شروع، دکمه‌ی «🔮 شروع فال» رو بزن."
)
HELP = (
    "🌙 راهنمای هلنا\n\n"
    "۱) یک کارت از ۲۴ کارت انتخاب کن.\n"
    "۲) یک رنگ از ۱۲ رنگ انتخاب کن.\n"
    "۳) بعد از مکث ۱۰ ثانیه‌ای، یک قلب از ۶ قلب انتخاب کن.\n"
    "۴) تصویر کارت انتخابی همراه کپشن فال برات ارسال می‌شه."
)
ABOUT = "✨ من هلنا هستم؛ فالگیر فانتزی و بازیگوش تو. 🕯️"


def numbered(items):
    return "\n".join(f"{i}) {item}" for i, item in enumerate(items, 1))


def get_number(value):
    value = (value or "").translate(DIGITS).strip()
    match = re.search(r"(?<!\d)\d{1,2}(?!\d)", value)
    return int(match.group()) if match else None


def start_session(user_id):
    SESSIONS[user_id] = {"step": "card"}
    return (
        "🕯️ مرحله‌ی اول | انتخاب کارت\n\n"
        "۲۴ کارت پیش روی توست؛ عدد کارت موردنظرت رو بفرست:\n\n"
        f"{numbered(CARDS)}"
    )


async def send_final_fortune(update, user_id, session):
    fortune = get_fortune(
        user_id,
        card=session["card"],
        color=session["color"],
        heart=session["heart"],
    )
    if not fortune:
        raise RuntimeError("Fortune engine returned an empty result.")

    caption = (
        "🔮 فال هلنا برای تو\n\n"
        f"🃏 کارت: {session['card']}\n"
        f"🎨 رنگ: {session['color_label']}\n"
        f"💗 قلب: {session['heart']}\n\n"
        "━━━━━━━━━━━━━━\n"
        f"{fortune}\n"
        "━━━━━━━━━━━━━━\n\n"
        "✨ برای گرفتن فال تازه، «💗 فال جدید» رو بزن."
    )
    # Telegram photo captions are limited to 1024 characters.
    if len(caption) > 1024:
        caption = caption[:1021].rstrip() + "…"

    image_path = get_card_image_path(session["card_number"])
    with image_path.open("rb") as photo:
        await update.effective_message.reply_photo(
            photo=photo,
            caption=caption,
        )


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(WELCOME, reply_markup=MENU_MARKUP)


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.effective_message
    text = (message.text or "").strip()
    user = update.effective_user
    if not user or not text:
        return

    # Prefix prevents Telegram sessions from colliding with Soroush user IDs.
    user_id = f"telegram:{user.id}"
    low = text.lower()

    if low in {"/start", "سلام", "سلام هلنا", "منو", "خانه", "منوی اصلی"}:
        SESSIONS.pop(user_id, None)
        await message.reply_text(WELCOME, reply_markup=MENU_MARKUP)
        return
    if "راهنما" in text:
        await message.reply_text(HELP, reply_markup=MENU_MARKUP)
        return
    if "درباره هلنا" in text:
        await message.reply_text(ABOUT, reply_markup=MENU_MARKUP)
        return
    if text in {"🔮 شروع فال", "💗 فال جدید", "شروع فال", "فال جدید", "فال", "فال بگیر"}:
        await message.reply_text(start_session(user_id))
        return

    session = SESSIONS.get(user_id)
    if session is None:
        await message.reply_text(
            "🌙 هنوز فالی شروع نکردیم. دکمه‌ی «🔮 شروع فال» رو بزن.",
            reply_markup=MENU_MARKUP,
        )
        return

    number = get_number(text)
    step = session.get("step")

    if step == "card":
        if number is None or not 1 <= number <= 24:
            await message.reply_text("🕯️ یک شماره از ۱ تا ۲۴ بفرست.")
            return
        session["card_number"] = number
        session["card"] = CARDS[number - 1]
        session["step"] = "color"
        await message.reply_text(
            f"🌙 کارت «{session['card']}» انتخاب شد!\n\n"
            "حالا یکی از ۱۲ رنگ رو انتخاب کن:\n\n"
            f"{numbered(COLOR_LABELS)}\n\n"
            "شماره‌ای از ۱ تا ۱۲ بفرست."
        )
        return

    if step == "color":
        if number is None or not 1 <= number <= 12:
            await message.reply_text("🎨 یک شماره از ۱ تا ۱۲ بفرست.")
            return
        session["color_number"] = number
        session["color"] = COLOR_NAMES[number - 1]
        session["color_label"] = COLOR_LABELS[number - 1]
        session["step"] = "waiting"
        await message.reply_text(
            f"🎨 رنگ «{session['color_label']}» انتخاب شد!\n\n"
            "🕯️ شمع‌های هلنا روشن شدن؛ ۱۰ ثانیه صبر کن..."
        )
        await asyncio.sleep(10)
        # A new session may have replaced this one during the pause.
        if SESSIONS.get(user_id) is not session or session.get("step") != "waiting":
            return
        session["step"] = "heart"
        await message.reply_text(
            "💗 مرحله‌ی سوم | انتخاب قلب\n\n"
            "یکی از این ۶ قلب رو انتخاب کن:\n\n"
            f"{numbered(HEARTS)}\n\n"
            "شماره‌ای از ۱ تا ۶ بفرست."
        )
        return

    if step == "waiting":
        await message.reply_text("🕯️ هلنا هنوز داره قلب‌ها رو آماده می‌کنه؛ چند لحظه صبر کن.")
        return

    if step == "heart":
        if number is None or not 1 <= number <= 6:
            await message.reply_text("💗 یک شماره از ۱ تا ۶ بفرست.")
            return
        session["heart_number"] = number
        session["heart"] = HEARTS[number - 1]
        SESSIONS.pop(user_id, None)
        try:
            await send_final_fortune(update, user_id, session)
        except Exception:
            log.exception("Telegram final photo/caption delivery failed")
            await message.reply_text(
                "⚠️ هلنا فال رو آماده کرد، اما ارسال تصویر به مشکل خورد. "
                "لطفاً یک بار «💗 فال جدید» رو امتحان کن."
            )
        return

    SESSIONS.pop(user_id, None)
    await message.reply_text(start_session(user_id))


def main():
    validate_card_images()
    log.info("Starting Helena Telegram adapter; 24 card images validated.")
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("fortune", start_command))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
