# -*- coding: utf-8 -*-
"""
HELENA Fortune Bot
Entry point: main.py
Requires: spluspy==2.2.12 and main_fortune.py beside this file.
Card images: cards/01_sun.jpg ... cards/24_magic_gate.jpg
GitHub Secret: SOROUSH_BOT_TOKEN

Important:
- No card image is sent during the selection stages.
- Only the selected card image is sent after the heart selection,
  with the complete fortune in its caption.
"""

import os
import re
import asyncio
import logging
from pathlib import Path
from typing import Any

from spluspy import Robot, ReplyKeyboardBuilder
from main_fortune import get_fortune

BUILD_TAG = "HELENA-FLOW-2026-12-14-V3-FINAL-ONLY"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
log = logging.getLogger("helena")

TOKEN = os.getenv("SOROUSH_BOT_TOKEN", "").strip()
if not TOKEN:
    raise RuntimeError(
        "SOROUSH_BOT_TOKEN is missing. Add it in GitHub repository "
        "Settings > Secrets and variables > Actions."
    )

bot = Robot(TOKEN)

BASE_DIR = Path(__file__).resolve().parent
CARDS_DIR = BASE_DIR / "cards"

MENU_LABELS = [
    "🔮 شروع فال",
    "💗 فال جدید",
    "🌙 راهنمای هلنا",
    "✨ درباره هلنا",
]


def make_menu():
    keyboard = ReplyKeyboardBuilder(resize_keyboard=True, is_persistent=True)
    for label in MENU_LABELS:
        keyboard.add_button(label)
    keyboard.adjust(2)
    return keyboard.as_markup()


MENU = make_menu()

CARDS = [
    "ماه‌نشان", "آینه‌ی راز", "شاه‌کلید", "ققنوس سپید",
    "باغ پنهان", "ستاره‌ی قطبی", "ساعت شنی", "پرنده‌ی زرین",
    "دروازه‌ی مه", "چراغ دریا", "تاج بلورین", "گل نیلوفری",
    "ماه‌گرفتگی", "رودخانه‌ی نقره‌ای", "گنجشک آبی", "قصر ابرها",
    "شمع بنفش", "قطب‌نمای عشق", "چشمه‌ی روشن", "بادبادک طلایی",
    "کلید زمردی", "پروانه‌ی شب", "پل رنگین‌کمان", "ستاره‌ی دنباله‌دار",
]

# The numbered file mapping is deliberate: card 1 always uses image 01,
# card 2 uses image 02, and so on. No image is sent before the final stage.
CARD_IMAGE_FILES = [
    "01_sun.jpg",
    "02_moon.jpg",
    "03_star.jpg",
    "04_love.jpg",
    "05_key.jpg",
    "06_crown.jpg",
    "07_tree.jpg",
    "08_journey.jpg",
    "09_home.jpg",
    "10_bouquet.jpg",
    "11_hourglass.jpg",
    "12_butterfly.jpg",
    "13_snake.jpg",
    "14_wolf.jpg",
    "15_fox.jpg",
    "16_dove.jpg",
    "17_crystal_ball.jpg",
    "18_rose.jpg",
    "19_winged_heart.jpg",
    "20_mask.jpg",
    "21_galaxy.jpg",
    "22_castle.jpg",
    "23_potion.jpg",
    "24_magic_gate.jpg",
]

COLORS = [
    "💜 بنفش", "🩵 آبی آسمانی", "💚 سبز زمردی", "🩷 صورتی",
    "💛 طلایی", "🩶 نقره‌ای", "❤️ قرمز یاقوتی", "🤍 سفید مرواریدی",
    "🩵 فیروزه‌ای", "💟 ارغوانی", "🧡 نارنجی کهربایی", "🖤 مشکی",
]

HEARTS = [
    "قلب یاقوتی ❤️",
    "قلب ماه‌نشان 💜",
    "قلب زمردی 💚",
    "قلب اقیانوسی 💙",
    "قلب طلایی 💛",
    "قلب سپید 🤍",
]

SESSIONS: dict[str, dict[str, Any]] = {}
DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def normalize_digits(value: str) -> str:
    return (value or "").translate(DIGITS).strip()


def extract_number(value: str):
    match = re.search(r"(?<!\d)\d{1,2}(?!\d)", normalize_digits(value))
    return int(match.group()) if match else None


def numbered(items) -> str:
    return "\n".join(f"{i}) {item}" for i, item in enumerate(items, 1))


def event_text(event) -> str:
    msg = getattr(event, "message", None)
    value = getattr(msg, "message", None) if msg is not None else None
    if value is None:
        value = getattr(event, "text", "")
    return str(value or "").strip()


def event_user_id(event) -> str:
    msg = getattr(event, "message", None)
    for obj, attr in (
        (event, "sender_id"),
        (event, "user_id"),
        (msg, "sender_id"),
        (msg, "author_id"),
        (event, "chat_id"),
    ):
        if obj is not None:
            value = getattr(obj, attr, None)
            if value is not None:
                return str(value)
    chat = getattr(event, "chat", None)
    chat_id = getattr(chat, "id", None) if chat is not None else None
    return str(chat_id if chat_id is not None else "unknown-user")


def event_chat_id(event):
    chat = getattr(event, "chat", None)
    chat_id = getattr(chat, "id", None) if chat is not None else None
    if chat_id is None:
        chat_id = getattr(event, "chat_id", None)
    if chat_id is None:
        msg = getattr(event, "message", None)
        chat_id = getattr(msg, "chat_id", None) if msg is not None else None
    return chat_id


async def reply(client, event, text: str, show_menu: bool = False):
    """Reply using the event first; attach the persistent keyboard when supported."""
    if show_menu:
        chat_id = event_chat_id(event)
        if chat_id is not None:
            try:
                await client.send_message(
                    chat_id=chat_id,
                    text=text,
                    reply_markup=MENU,
                )
                return
            except Exception:
                log.exception("Keyboard send failed; trying a plain event reply.")
    await event.reply(text)


async def send_final_card(client, event, card_number: int, caption: str):
    """
    Send exactly one image, and only after all choices are complete.
    If the image is missing or the media API fails, send the text result
    instead of silently losing the fortune.
    """
    if not 1 <= card_number <= len(CARD_IMAGE_FILES):
        await reply(client, event, caption, show_menu=True)
        return

    image_path = CARDS_DIR / CARD_IMAGE_FILES[card_number - 1]
    if not image_path.is_file():
        log.error("Selected card image is missing: %s", image_path)
        await reply(
            client,
            event,
            caption + "\n\n⚠️ تصویر این کارت در پوشه‌ی cards پیدا نشد.",
            show_menu=True,
        )
        return

    chat_id = event_chat_id(event)
    if chat_id is None:
        log.error("Cannot determine chat_id; sending fortune as text.")
        await reply(client, event, caption, show_menu=True)
        return

    try:
        # SplusPy Robot supports send_photo(chat_id, photo, caption=...).
        await client.send_photo(
            chat_id=chat_id,
            photo=str(image_path),
            caption=caption,
            reply_markup=MENU,
        )
    except Exception:
        log.exception("Could not send final tarot image; falling back to text.")
        try:
            await client.send_photo(
                chat_id=chat_id,
                photo=str(image_path),
                caption=caption,
            )
        except Exception:
            log.exception("Photo retry failed; sending fortune as plain text.")
            await reply(client, event, caption, show_menu=True)


def card_stage_text() -> str:
    return (
        "🕯️ **مرحله‌ی اول | انتخاب کارت**\n\n"
        "۲۴ کارت پیش روی توست...\n"
        "زیاد فکر نکن؛ کارتی رو انتخاب کن که اول از همه توجهت رو جلب می‌کنه. 🌙\n\n"
        "✨ **فهرست کارت‌ها:**\n"
        f"{numbered(CARDS)}\n\n"
        "عدد کارت موردنظرت رو بفرست (۱ تا ۲۴).\n"
        "🃏 تصویر کارت بعد از پایان همه‌ی انتخاب‌ها نمایش داده می‌شه."
    )


WELCOME = (
    "🔮 سلام! من هلنا هستم؛ راهنمای فانتزی رازهای تو. 🌙\n\n"
    "برای شروع، دکمه‌ی «🔮 شروع فال» رو بزن."
)
HELP = (
    "🌙 **راهنمای هلنا**\n\n"
    "۱) یکی از ۲۴ کارت رو با شماره انتخاب کن.\n"
    "۲) یکی از ۱۲ رنگ رو با شماره انتخاب کن.\n"
    "۳) بعد از مکث ۱۰ ثانیه‌ای، یکی از ۶ قلب رو انتخاب کن.\n"
    "۴) در پایان فقط تصویر کارت انتخابی، همراه کپشن فال، نمایش داده می‌شه.\n\n"
    "در مراحل انتخاب، هیچ عکسی ارسال نمی‌شه.\n"
    "برای شروع دوباره، «💗 فال جدید» رو بزن."
)
ABOUT = (
    "✨ من هلنا هستم؛ فالگیر فانتزی و بازیگوش تو.\n"
    "با انتخاب کارت، رنگ و قلب، یک فال برات باز می‌کنم. 🕯️"
)


def is_start(text: str) -> bool:
    t = (text or "").strip().lower()
    return t in {
        "🔮 شروع فال", "💗 فال جدید", "شروع فال", "فال جدید",
        "فال", "فال بگیر", "/start", "/fortune", "start", "fortune",
    }


def start_session(user_id: str):
    SESSIONS[user_id] = {"step": "card"}
    return card_stage_text()


@bot.on_message()
async def handle_message(client, event):
    text = event_text(event)
    user_id = event_user_id(event)
    if not text:
        return

    log.info(
        "Incoming message | build=%s | user=%s | text=%r",
        BUILD_TAG, user_id, text[:100]
    )

    try:
        low = text.lower()

        if low in {"/start", "سلام", "سلام هلنا", "منو", "خانه", "منوی اصلی"}:
            await reply(client, event, WELCOME, show_menu=True)
            return

        if "راهنما" in text:
            await reply(client, event, HELP, show_menu=True)
            return

        if "درباره هلنا" in text:
            await reply(client, event, ABOUT, show_menu=True)
            return

        if is_start(text):
            await reply(client, event, start_session(user_id))
            return

        session = SESSIONS.get(user_id)
        if session is None:
            await reply(
                client, event,
                "🌙 هنوز فالی شروع نکردیم. دکمه‌ی «🔮 شروع فال» رو بزن.",
                show_menu=True,
            )
            return

        number = extract_number(text)
        step = session.get("step")

        if step == "card":
            if number is None or not 1 <= number <= 24:
                await reply(client, event, "🕯️ یک شماره از ۱ تا ۲۴ بفرست.")
                return
            session["card_number"] = number
            session["card"] = CARDS[number - 1]
            session["step"] = "color"
            await reply(
                client, event,
                f"🌙 کارت **{session['card']}** انتخاب شد!\n\n"
                "حالا یکی از ۱۲ رنگ رو انتخاب کن:\n\n"
                f"{numbered(COLORS)}\n\n"
                "شماره‌ای از ۱ تا ۱۲ بفرست.",
            )
            return

        if step == "color":
            if number is None or not 1 <= number <= 12:
                await reply(client, event, "🎨 یک شماره از ۱ تا ۱۲ بفرست.")
                return
            session["color_number"] = number
            session["color"] = COLORS[number - 1]
            session["step"] = "waiting"
            await reply(
                client, event,
                f"🎨 رنگ **{session['color']}** انتخاب شد!\n\n"
                "🕯️ شمع‌های هلنا روشن شدن؛ ۱۰ ثانیه صبر کن...",
            )
            await asyncio.sleep(10)
            if SESSIONS.get(user_id) is not session or session.get("step") != "waiting":
                return
            session["step"] = "heart"
            await reply(
                client, event,
                "💗 **مرحله‌ی سوم | انتخاب قلب**\n\n"
                "یکی از این ۶ قلب رو انتخاب کن:\n\n"
                f"{numbered(HEARTS)}\n\n"
                "شماره‌ای از ۱ تا ۶ بفرست.",
            )
            return

        if step == "waiting":
            await reply(
                client, event,
                "🕯️ هلنا هنوز داره قلب‌ها رو آماده می‌کنه؛ چند لحظه صبر کن."
            )
            return

        if step == "heart":
            if number is None or not 1 <= number <= 6:
                await reply(client, event, "💗 یک شماره از ۱ تا ۶ بفرست.")
                return

            session["heart_number"] = number
            session["heart"] = HEARTS[number - 1]

            try:
                # Pass all three actual selections into the fortune engine.
                fortune = get_fortune(
                    user_id,
                    card=session["card"],
                    color=session["color"],
                    heart=session["heart"],
                )
            except TypeError:
                # Compatibility fallback for an older fortune-engine signature.
                log.exception(
                    "get_fortune does not accept card/color/heart; using legacy call."
                )
                fortune = get_fortune(user_id)

            if not fortune:
                fortune = "ستاره‌ها فعلاً ساکتن؛ کمی بعد دوباره امتحان کن. 🌙"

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

            selected_card_number = session["card_number"]
            SESSIONS.pop(user_id, None)

            # This is the ONLY place where a tarot image is sent.
            await send_final_card(client, event, selected_card_number, result)
            return

        SESSIONS.pop(user_id, None)
        await reply(client, event, start_session(user_id))

    except Exception:
        log.exception("Message handler failed")
        try:
            await event.reply("⚠️ هلنا به مشکل خورد. دوباره «💗 فال جدید» رو بزن.")
        except Exception:
            log.exception("Could not send error message")


if __name__ == "__main__":
    log.info("Starting %s", BUILD_TAG)
    bot.run()
