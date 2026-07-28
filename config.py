import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()


class Config:
    # --- امنیت ---
    SECRET_KEY = os.environ.get("SECRET_KEY") or os.urandom(64).hex()
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600

    # --- دیتابیس ---
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///platform.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # --- سشن ---
    PERMANENT_SESSION_LIFETIME = timedelta(hours=12)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    # --- محدودیت نرخ ---
    RATELIMIT_DEFAULT = "60/minute"
    RATELIMIT_STORAGE_URI = "memory://"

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
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123456")

    # --- تسک ---
    TASK_EXPIRE_MINUTES = int(os.environ.get("TASK_EXPIRE_MINUTES", 5))
    MAX_CONCURRENT_TASKS = int(os.environ.get("MAX_CONCURRENT_TASKS", 3))