"""راه‌انداز اپ دسکتاپ RBR.

اگر pywebview نصب باشد پنجرهٔ بومی باز می‌شود؛ در غیر این صورت
سرور محلی بالا می‌آید و مرورگر پیش‌فرض باز می‌شود.

    python desktop_app.py
"""
import os
import sys
import threading
import time
import webbrowser

# اجرای توسعه بدون reloader تا ورکر تسک خودکار دو بار ساخته نشود.
os.environ.setdefault("FLASK_ENV", os.environ.get("FLASK_ENV", "development"))

from app import app  # noqa: E402
from core.services.auto_task_service import AutoTaskService  # noqa: E402


HOST = os.environ.get("RBR_HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", os.environ.get("RBR_PORT", 3939)))
URL = f"http://{HOST}:{PORT}"


def _run_flask():
    app.run(host=HOST, port=PORT, debug=False, use_reloader=False, threaded=True)


def main():
    server = threading.Thread(target=_run_flask, daemon=True, name="RBR-Flask")
    server.start()

    for _ in range(50):
        try:
            import urllib.request
            urllib.request.urlopen(URL + "/healthz", timeout=0.4)
            break
        except Exception:
            time.sleep(0.15)

    try:
        import webview
    except ImportError:
        webbrowser.open(URL)
        print(f"RBR روی {URL} اجرا شد. برای پنجرهٔ بومی: pip install pywebview")
        try:
            while server.is_alive():
                time.sleep(0.5)
        except KeyboardInterrupt:
            pass
        finally:
            AutoTaskService.stop_worker()
        return

    window = webview.create_window(
        title="RBR — عضوگیری هوشمند",
        url=URL,
        width=1360,
        height=860,
        min_size=(980, 640),
        text_select=True,
        confirm_close=True,
    )
    webview.start()
    AutoTaskService.stop_worker()
    return window


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        AutoTaskService.stop_worker()
        sys.exit(0)
