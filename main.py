# -*- coding: utf-8 -*-
"""
HELENA Fortune Bot
Entry point: main.py
Requires: spluspy==2.2.12 and main_fortune.py beside this file.
Card images are embedded in tarot_cards.py and restored to cards/ automatically.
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
from typing import Any

from spluspy import Robot, ReplyKeyboardBuilder
from main_fortune import get_fortune
from tarot_cards import get_card_image_path, validate_card_images

BUILD_TAG = "HELENA-FLOW-2026-12-14-V6-VERIFIED-CARD-CAPTION"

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
    def read(obj, key):
        if isinstance(obj, dict):
            return obj.get(key)
        return getattr(obj, key, None)

    chat_id = read(read(event, "chat"), "id")
    if chat_id is None:
        chat_id = read(event, "chat_id")
    if chat_id is None:
        chat_id = read(read(event, "message"), "chat_id")
    return str(chat_id) if chat_id is not None else None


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
    """Send the selected card image with the entire fortune in its caption."""
    if not 1 <= card_number <= 24:
        raise ValueError(f"Invalid selected card number: {card_number}")

    chat_id = event_chat_id(event)
    if not chat_id:
        raise RuntimeError("Could not determine destination chat ID.")

    image_path = get_card_image_path(card_number)
    if not image_path.is_file() or image_path.stat().st_size < 5000:
        raise FileNotFoundError(f"Selected card image is missing or invalid: {image_path}")

    safe_caption = caption.replace("**", "").replace("__", "")
    if len(safe_caption) > 1000:
        safe_caption = safe_caption[:997].rstrip() + "…"

    # Robot.send_photo uses the Bot API multipart upload for file objects.
    # Passing a local path as a string makes this client treat it as an HTTP URL.
    with image_path.open("rb") as image_file:
        sent_message = await client.send_photo(
            chat_id=chat_id,
            photo=image_file,
            caption=safe_caption,
        )
    if sent_message is None:
        raise RuntimeError("Photo send returned no message.")
    log.info(
        "Final tarot photo sent | card=%02d | image=%s | chat_id=%s | caption_chars=%d",
        card_number, image_path.name, chat_id, len(safe_caption)
    )
    return sent_message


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
                f"{numbered(COLOR_LABELS)}\n\n"
                "شماره‌ای از ۱ تا ۱۲ بفرست.",
            )
            return

        if step == "color":
            if number is None or not 1 <= number <= 12:
                await reply(client, event, "🎨 یک شماره از ۱ تا ۱۲ بفرست.")
                return
            session["color_number"] = number
            session["color"] = COLOR_NAMES[number - 1]
            session["color_label"] = COLOR_LABELS[number - 1]
            session["step"] = "waiting"
            await reply(
                client, event,
                f"🎨 رنگ **{session['color_label']}** انتخاب شد!\n\n"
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

            fortune = get_fortune(
                user_id,
                card=session["card"],
                color=session["color"],
                heart=session["heart"],
            )
            if not fortune:
                raise RuntimeError("Fortune engine returned an empty result.")

            result = (
                "🔮 **فال هلنا برای تو**\n\n"
                f"🃏 کارت: {session['card']}\n"
                f"🎨 رنگ: {session['color_label']}\n"
                f"💗 قلب: {session['heart']}\n\n"
                "━━━━━━━━━━━━━━\n"
                f"{fortune}\n"
                "━━━━━━━━━━━━━━\n\n"
                "✨ برای گرفتن فال تازه، «💗 فال جدید» رو بزن."
            )

            selected_card_number = session["card_number"]
            SESSIONS.pop(user_id, None)

            # The fortune is delivered only as the caption of the selected image.
            # If photo delivery fails, never send the fortune as a separate text message.
            try:
                await send_final_card(client, event, selected_card_number, result)
            except Exception:
                log.exception("Final photo/caption delivery failed.")
                await reply(
                    client, event,
                    "⚠️ هلنا فال رو آماده کرد، اما ارسال تصویر به مشکل خورد. "
                    "لطفاً یک بار «💗 فال جدید» رو امتحان کن."
                )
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
    validate_card_images()
    log.info("Starting %s | all 24 card images validated", BUILD_TAG)
    bot.run()
