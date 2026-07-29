import os
import warnings
from datetime import timedelta

from dotenv import load_dotenv

from core.utils import derive_encryption_key

load_dotenv()

IS_PRODUCTION = os.environ.get("FLASK_ENV", "development") == "production"


class Config:
    # --- امنیت ---
    # SECRET_KEY باید حتماً از محیط بیاید؛ در production نبود آن خطا می‌دهد.
    SECRET_KEY = os.environ.get("SECRET_KEY")
    if not SECRET_KEY:
        if IS_PRODUCTION:
            raise RuntimeError(
                "متغیر محیطی SECRET_KEY تنظیم نشده است. "
                "در حالت production باید یک کلید تصادفی قوی تعیین کنید."
            )
        SECRET_KEY = "dev-only-insecure-key-do-not-use-in-production"
        warnings.warn(
            "SECRET_KEY از محیط تنظیم نشده؛ از کلید ناامن توسعه استفاده می‌شود.",
            stacklevel=2,
        )

    # کلید رمزنگاری داده‌های حساس (سشن پیام‌رسان‌ها). اگر جدا تعیین نشود،
    # به‌صورت امن از SECRET_KEY derivation می‌شود.
    ENCRYPTION_KEY = os.environ.get("ENCRYPTION_KEY") or derive_encryption_key(SECRET_KEY)

    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600
    WTF_CSRF_SSL_STRICT = IS_PRODUCTION

    # --- هدرهای امنیتی ---
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = IS_PRODUCTION
    PREFERRED_URL_SCHEME = "https" if IS_PRODUCTION else "http"

    # --- دیتابیس ---
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///platform.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # --- سشن ---
    PERMANENT_SESSION_LIFETIME = timedelta(hours=12)

    # --- محدودیت نرخ ---
    # در production از Redis استفاده شود تا بین workerها مشترک باشد.
    RATELIMIT_DEFAULT = "120/minute"
    RATELIMIT_STORAGE_URI = os.environ.get("RATELIMIT_STORAGE_URI", "memory://")
    RATELIMIT_HEADERS_ENABLED = True

    # --- سکه ---
    COINS_PER_JOIN = int(os.environ.get("COINS_PER_JOIN", 3))
    COINS_PER_ORDER_MEMBER = int(os.environ.get("COINS_PER_ORDER_MEMBER", 5))
    INITIAL_COINS = int(os.environ.get("INITIAL_COINS", 0))

    # --- پرداخت ---
    CARD_NUMBER = os.environ.get("CARD_NUMBER", "6037-XXXX-XXXX-XXXX")
    CARD_HOLDER = os.environ.get("CARD_HOLDER", "نام صاحب کارت")
    COIN_PRICE_TOMAN = int(os.environ.get("COIN_PRICE_TOMAN", 500))
    MIN_BUY_COINS = int(os.environ.get("MIN_BUY_COINS", 10))

    # --- ادمین ---
    ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD")
    if not ADMIN_PASSWORD:
        if IS_PRODUCTION:
            raise RuntimeError(
                "متغیر محیطی ADMIN_PASSWORD تنظیم نشده است. "
                "برای ساخت نخستین ادمین باید رمز قوی تعیین کنید."
            )
        ADMIN_PASSWORD = "ChangeMe!Dev123"
        warnings.warn(
            "ADMIN_PASSWORD از محیط تنظیم نشده؛ از رمز موقت توسعه استفاده می‌شود.",
            stacklevel=2,
        )

    # --- تسک ---
    TASK_EXPIRE_MINUTES = int(os.environ.get("TASK_EXPIRE_MINUTES", 5))
    MAX_CONCURRENT_TASKS = int(os.environ.get("MAX_CONCURRENT_TASKS", 3))

    # --- کلیدهای API پلتفرم‌ها (هرگز در کد hardcode نشوند) ---
    BALE_API_KEY = os.environ.get("BALE_API_KEY", "")
    BALE_APP_ID = int(os.environ.get("BALE_APP_ID", 4))
    TELEGRAM_API_ID = int(os.environ.get("TELEGRAM_API_ID", 0))
    TELEGRAM_API_HASH = os.environ.get("TELEGRAM_API_HASH", "")
