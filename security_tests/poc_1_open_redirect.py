"""
PoC #1 — Open Redirect در لاگین
================================
باگ: پارامتر next بدون اعتبارسنجی به redirect داده می‌شود.
نتیجه: بعد از لاگینِ موفق، کاربر به دامنه‌ی دلخواه مهاجم هدایت می‌شود (فیشینگ).

امید: نسخه‌ی قدیمی -> VULNERABLE ، نسخه‌ی پچ‌شده -> SECURE
"""
from config import BASE_URL
import requests

EVIL = "https://evil-phishing.example.com/fake-bale"


def main():
    # فقط بررسی می‌کنیم سرور بدون هیچ لاگینی، next خارجی را در redirect نگه می‌دارد یا نه.
    r = requests.get(f"{BASE_URL}/auth/login", params={"next": EVIL}, allow_redirects=False)

    # اگر فرم لاگین، next خارجی را داخل action یا hidden field حفظ کند = آسیب‌پذیر
    if EVIL in r.text:
        print("[VULNERABLE] Open Redirect: مقدار next خارجی در صفحه‌ی لاگین حفظ شد.")
        print(f"             مثال حمله: {BASE_URL}/auth/login?next={EVIL}")
        return

    # حالت دوم: اگر کسی لاگین باشد و مستقیم redirect شود
    print("[SECURE] مقدار next خارجی در صفحه حفظ نشد (در صورت لاگین هم باید به host محدود شود).")


if __name__ == "__main__":
    main()
