ربات فالگیر هلنا
فایل‌های ضروری
- main.py — اتصال سروش‌پلاس، منوی دائمی و مراحل انتخاب فال
- main_fortune.py — بانک تعبیرها و ساخت فال بر اساس انتخاب واقعی کاربر
- requirements.txt — کتابخانه‌های لازم
- .github/workflows/helena.yml — اجرای خودکار در GitHub Actions
تنظیم توکن
در GitHub به مسیر Settings → Secrets and variables → Actions برو و یک Repository Secret بساز:
- Name: SOROUSH_BOT_TOKEN
- Value: توکن ربات هلنا
اجرای محلی
python -m pip install -r requirements.txt
python main.py
روند فال
۲۴ کارت ← ۱۲ رنگ ← مکث ۱۰ ثانیه‌ای ← ۶ قلب ← نمایش فال

فال‌ها محتوای سرگرمی و نمادین هستند و پیش‌گویی قطعی محسوب نمی‌شوند.
