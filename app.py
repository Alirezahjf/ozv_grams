import os

from core import create_app
from core.services.auto_task_service import AutoTaskService

app = create_app()

# شروع ورکر تسک خودکار
with app.app_context():
    AutoTaskService.start_worker(app)

if __name__ == "__main__":
    # حالت debug فقط در محیط توسعه فعال می‌شود.
    is_dev = os.environ.get("FLASK_ENV", "development") == "development"
    port = int(os.environ.get("PORT", 3939))
    try:
        app.run(debug=is_dev, host="0.0.0.0", port=port, use_reloader=False)
    finally:
        AutoTaskService.stop_worker()
