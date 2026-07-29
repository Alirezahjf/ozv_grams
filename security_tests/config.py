"""تنظیمات مشترک اسکریپت‌های تست امنیتی."""
import requests

BASE_URL = "http://127.0.0.1:3939"

# یک کاربر عادی که خودتان می‌سازید
USER = {"username": "testuser", "password": "Test123456"}
# ادمین (پیش‌فرض پروژه: admin / admin123456)
ADMIN = {"username": "admin", "password": "admin123456"}


def login(creds: dict) -> requests.Session:
    """لاگین و برگرداندن session همراه با CSRF token."""
    s = requests.Session()
    r = s.get(f"{BASE_URL}/auth/login")
    token = _extract_csrf(r.text)
    s.post(f"{BASE_URL}/auth/login", data={
        "csrf_token": token,
        "username": creds["username"],
        "password": creds["password"],
    })
    return s


def get_csrf(html: str) -> str:
    return _extract_csrf(html)


def _extract_csrf(html: str) -> str:
    import re
    m = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', html)
    if m:
        return m.group(1)
    m = re.search(r'value="([^"]+)"[^>]*name="csrf_token"', html)
    return m.group(1) if m else ""
