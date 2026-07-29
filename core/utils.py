"""ابزارهای مشترک: پاک‌سازی ورودی، اعتبارسنجی لینک، redirect امن و رمزنگاری."""
import base64
import hashlib
import re
from urllib.parse import urlparse

import bleach
from cryptography.fernet import Fernet
from flask import current_app, request


def sanitize_input(text: str) -> str:
    if not text:
        return ""
    return bleach.clean(text.strip())


def is_valid_bale_link(link: str) -> bool:
    patterns = [
        r"^@[\w]+$",
        r"^https?://ble\.ir/[\w/]+$",
        r"^ble\.ir/[\w/]+$",
        r"^\d+$",
        r"^\d+\|\d+$",
    ]
    link = link.strip()
    return any(re.match(p, link) for p in patterns)


def format_coins(amount: int) -> str:
    return f"{amount:,}"


# ---------------------------------------------------------------------------
# redirect امن — جلوی Open Redirect را می‌گیرد
# ---------------------------------------------------------------------------
def safe_redirect(target, fallback_endpoint="dashboard.index"):
    """
    فقط به مسیرهای داخلیِ همان host اجازه‌ی redirect می‌دهد.
    هر مقدار خارجی یا protocol-relative به صفحه‌ی fallback بازمی‌گردد.
    """
    from flask import redirect, url_for

    if not target:
        return redirect(url_for(fallback_endpoint))

    parsed = urlparse(target)
    # netloc خالی و scheme خالی => مسیر نسبی داخلی
    if parsed.netloc != "" or parsed.scheme != "":
        # اگر netloc دقیقاً host فعلی باشد مجاز است، در غیر این صورت رد می‌شود
        if parsed.netloc not in ("", request.host):
            return redirect(url_for(fallback_endpoint))
    return redirect(target)


# ---------------------------------------------------------------------------
# رمزنگاری شفاف داده‌های حساس (مثل سشن پیام‌رسان‌ها) در حالت استراحت
# ---------------------------------------------------------------------------
def _fernet() -> Fernet:
    key = current_app.config["ENCRYPTION_KEY"]
    if isinstance(key, str):
        key = key.encode()
    return Fernet(key)


def derive_encryption_key(secret_key: str) -> bytes:
    """از SECRET_KEY یک کلید Fernet معتبر (url-safe base64 32-byte) می‌سازد."""
    digest = hashlib.sha256(secret_key.encode()).digest()
    return base64.urlsafe_b64encode(digest)


def encrypt_value(plain: str) -> str:
    if plain is None:
        return None
    return _fernet().encrypt(plain.encode()).decode()


def decrypt_value(token: str) -> str:
    if token is None:
        return None
    return _fernet().decrypt(token.encode()).decode()
