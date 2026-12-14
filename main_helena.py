# -*- coding: utf-8 -*-
"""
HELENA | ربات فال‌گیر مرحله‌ای سروش‌پلاس
منوی دائمی -> ۲۴ کارت عددی -> ۱۲ رنگ عددی -> مکث ۱۰ ثانیه‌ای
-> ۶ قلب عددی -> فال نهایی

نیازمند:
    spluspy==2.2.12
    main_fortune.py در کنار این فایل

GitHub Secret:
    SOROUSH_BOT_TOKEN
"""

import os
import re
import asyncio
import logging

from spluspy import Robot, ReplyKeyboardBuilder
from main_fortune import get_fortune, get_fortune_count

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | HELENA | %(levelname)s | %(message)s"
)
log = logging.getLogger("helena")

TOKEN = os.getenv("SOROUSH_BOT_TOKEN", "").strip()
if not TOKEN:
    raise RuntimeError("GitHub Secret با نام SOROUSH_BOT_TOKEN تنظیم نشده است.")

bot = Robot(TOKEN)

# منوی دائمی؛ دقیقاً با همان روش نسخه سالم الهام
MAIN_MENU = ReplyKeyboardBuilder(
    resize_keyboard=True,
    is_persistent=True
)
for button_text in (
    "🔮 شروع فال",
    "💗 فال جدید",
    "🌙 راهنمای ربات",
    "✨ درباره هلنا",
):
    MAIN_MENU.add_button(button_text)
MAIN_MENU.adjust(2)


def menu_markup():
    return MAIN_MENU.as_markup()


user_sessions = {}

CARDS = [
    "ماه‌نشان", "آینه‌ی راز", "شاه‌کلید", "ققنوس سپید",
    "باغ پنهان", "ستاره‌ی قطبی", "ساعت شنی", "پرنده‌ی زرین",
    "دروازه‌ی مه", "چراغ دریا", "تاج بلورین", "گل نیلوفر",
    "کتاب خاموش", "قطره‌ی باران", "قصر ابرها", "نقاب نقره‌ای",
    "فانوس دوردست", "صدف آبی", "شاخه‌ی زیتون", "پل سپیده",
    "گنجشک طلایی", "رودخانه‌ی آینه", "کلید فیروزه‌ای", "شمع بنفش"
]

COLORS = [
    "یاقوتی ❤️", "آبی آسمانی 🩵", "بنفش 💜", "سبز زمردی 💚",
    "طلایی 💛", "نقره‌ای 🤍", "صورتی 🌸", "فیروزه‌ای 🩵",
    "نارنجی 🧡", "سرمه‌ای 💙", "یاسی 🪻", "سفید 🕊️"
]

HEARTS = [
    "قلب سپیده 🤍", "قلب ماه 🌙", "قلب شکوفه 🌸",
    "قلب ستاره ⭐", "قلب دریا 🌊", "قلب آتشین ❤️"
]


def normalize_digits(value):
    table = str.maketrans(
        "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
        "01234567890123456789"
    )
    return str(value).translate(table)


def extract_number(value):
    # فقط یک عدد مستقل می‌پذیریم؛ متن‌هایی مثل «کارت ۲» هم قابل قبول‌اند.
    match = re.search(r"\d+", normalize_digits(value))
    return int(match.group()) if match else None


def numbered_list(items):
    return "\n".join(
        f"{i}. {name}" for i, name in enumerate(items, 1)
    )


def is_fortune_request(text):
    value = str(text or "").strip().lower()
    return value in (
        "فال", "شروع فال", "فال بگیر", "🔮 فال",
        "/fortune", "fortune", "🔮 شروع فال", "💗 فال جدید"
    )


async def reply(event, text):
    await event.reply(text)


async def reply_with_menu(client, event, text):
    """ارسال پیام همراه با منوی دائمی، مطابق الگوی نسخه سالم الهام."""
    chat = getattr(event, "chat", None)
    chat_id = getattr(chat, "id", None)

    if chat_id is None:
        await event.reply(text)
        return

    await client.send_message(
        chat_id=chat_id,
        text=text,
        reply_markup=menu_markup()
    )


def start_reading(user_id):
    user_sessions[user_id] = {
        "step": "card",
        "round": object()
    }
    return (
        "🌙✨ به تالار رازهای هلنا خوش اومدی!\n\n"
        "🕯️ مرحله‌ی اول | انتخاب کارت\n\n"
        "۲۴ کارت رازآلود پیش روی توست. یکی رو انتخاب کن:\n\n"
        + numbered_list(CARDS)
        + "\n\nفقط شماره‌ی کارت رو از ۱ تا ۲۴ بفرست."
    )


@bot.on_message()
async def handle_message(client, event):
    try:
        message_obj = getattr(event, "message", None)
        text = (
            getattr(message_obj, "message", "")
            or getattr(event, "text", "")
            or ""
        )
        text = str(text).strip()
        if not text:
            return

        user_id = (
            getattr(event, "sender_id", None)
            or getattr(event, "user_id", None)
            or getattr(message_obj, "sender_id", None)
            or getattr(message_obj, "author_id", None)
            or getattr(getattr(event, "chat", None), "id", None)
            or "unknown-user"
        )
        user_id = str(user_id)
        normalized = text.lower().strip()

        # شروع / خانه
        if normalized in ("/start", "شروع", "سلام", "خانه", "🏠 خانه", "salam", "hello"):
            user_sessions.pop(user_id, None)
            await reply_with_menu(
                client, event,
                "🌙✨ به دنیای هلنا خوش اومدی...\n\n"
                "من هلنا هستم؛ نگهبان قصه‌های کوچک و رازهای خیال‌انگیز. 🕯️\n\n"
                "برای شروع، «🔮 شروع فال» رو انتخاب کن. 🤍"
            )
            return

        # شروع فال تازه
        if is_fortune_request(text):
            await reply_with_menu(client, event, start_reading(user_id))
            return

        if normalized in ("🌙 راهنمای ربات", "راهنما", "راهنمای ربات"):
            user_sessions.pop(user_id, None)
            await reply_with_menu(
                client, event,
                "🌙 راهنمای کوچک هلنا\n\n"
                "۱) شروع فال رو بزن.\n"
                "۲) شماره یکی از ۲۴ کارت رو بفرست.\n"
                "۳) شماره یکی از ۱۲ رنگ رو بفرست.\n"
                "۴) ده ثانیه مکث کن.\n"
                "۵) شماره یکی از ۶ قلب رو بفرست.\n"
                "۶) روایت نمادین هلنا برات نمایش داده می‌شه. ✨"
            )
            return

        if normalized in ("✨ درباره هلنا", "درباره هلنا", "درباره"):
            user_sessions.pop(user_id, None)
            await reply_with_menu(
                client, event,
                "🪞 درباره‌ی هلنا\n\n"
                "هلنا یک فال‌گیر داستانی و خیال‌پردازه؛ با روایت‌هایی "
                "برای عشق، خانواده، دوستی، درس، پیشرفت، کار، سفر و تغییر.\n\n"
                "فال‌ها برای سرگرمی و تأمل‌اند، نه پیش‌گویی قطعی. 🌿"
            )
            return

        session = user_sessions.get(user_id)
        if not session:
            await reply_with_menu(
                client, event,
                "🌙 من آماده‌ام! برای باز کردن کارت‌ها «🔮 شروع فال» رو بزن."
            )
            return

        number = extract_number(text)
        step = session.get("step")

        if step == "card":
            if number is None or not 1 <= number <= len(CARDS):
                await reply(
                    event,
                    "🪞 لطفاً فقط یک شماره از ۱ تا ۲۴ بفرست تا کارتت انتخاب بشه."
                )
                return

            session["card_number"] = number
            session["card"] = CARDS[number - 1]
            session["step"] = "color"

            await reply(
                event,
                f"🃏 کارت شماره {number}، «{session['card']}» انتخاب شد.\n\n"
                "🎨 مرحله‌ی دوم | انتخاب رنگ\n\n"
                "از بین ۱۲ رنگ زیر یکی رو انتخاب کن:\n\n"
                + numbered_list(COLORS)
                + "\n\nفقط شماره‌ی رنگ رو از ۱ تا ۱۲ بفرست."
            )
            return

        if step == "color":
            if number is None or not 1 <= number <= len(COLORS):
                await reply(
                    event,
                    "🎨 لطفاً فقط یک شماره از ۱ تا ۱۲ برای انتخاب رنگ بفرست."
                )
                return

            session["color_number"] = number
            session["color"] = COLORS[number - 1]
            session["step"] = "heart_wait"
            round_token = session["round"]

            await reply(
                event,
                f"🎨 رنگ شماره {number}، «{session['color']}» انتخاب شد.\n\n"
                "🕯️ حالا ده ثانیه به خواسته‌ات فکر کن...\n"
                "یک نفس آرام بکش و این چند لحظه رو به خودت اختصاص بده. 🤍"
            )

            await asyncio.sleep(10)

            current = user_sessions.get(user_id)
            if current is not session or current.get("round") is not round_token:
                return

            session["step"] = "heart"
            await reply(
                event,
                "💗 مرحله‌ی سوم | انتخاب قلب\n\n"
                "شش قلب باقی مونده؛ یکی رو انتخاب کن:\n\n"
                + numbered_list(HEARTS)
                + "\n\nفقط شماره‌ی قلب رو از ۱ تا ۶ بفرست."
            )
            return

        if step == "heart_wait":
            await reply(
                event,
                "⏳ مکث ده‌ثانیه‌ای هنوز تموم نشده؛ کمی دیگه صبر کن. 💗"
            )
            return

        if step == "heart":
            if number is None or not 1 <= number <= len(HEARTS):
                await reply(
                    event,
                    "💗 لطفاً فقط یک شماره از ۱ تا ۶ برای انتخاب قلب بفرست."
                )
                return

            session["heart_number"] = number
            session["heart"] = HEARTS[number - 1]

            # دریافت فال پیش از پاک‌کردن نشست
            fortune = get_fortune(user_id)
            result = (
                "🌙✨ روایت هلنا برای تو آماده‌ست ✨🌙\n\n"
                f"🃏 کارت: {session['card']}\n"
                f"🎨 رنگ: {session['color']}\n"
                f"💗 قلب: {session['heart']}\n\n"
                "━━━━━━━━━━━━━━\n\n"
                f"{fortune}\n\n"
                "━━━━━━━━━━━━━━\n"
                "🌿 این روایت نمادین و برای سرگرمیه؛ "
                "تصمیم‌های مهمت رو بر پایه‌ی واقعیت و فکر خودت بگیر.\n\n"
                "برای فال تازه، «💗 فال جدید» رو بزن."
            )

            user_sessions.pop(user_id, None)
            await reply_with_menu(client, event, result)
            return

        user_sessions.pop(user_id, None)
        await reply_with_menu(
            client, event,
            "🌙 مسیر انتخاب‌ها از نو باز شد. «🔮 شروع فال» رو بزن."
        )

    except Exception:
        log.exception("خطا در پردازش پیام هلنا")
        try:
            await event.reply(
                "🌙 در پردازش پیام خطایی رخ داد. لطفاً دوباره تلاش کن."
            )
        except Exception:
            log.exception("ارسال پیام خطا ناموفق بود")


if __name__ == "__main__":
    log.info(
        "هلنا روشن شد | تعداد روایت‌ها: %s",
        get_fortune_count()
    )
    bot.run()
