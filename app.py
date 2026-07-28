from core import create_app
from core.services.auto_task_service import AutoTaskService

app = create_app()

# شروع ورکر تسک خودکار
with app.app_context():
    AutoTaskService.start_worker(app)

if __name__ == "__main__":
    try:
        app.run(debug=True, host="0.0.0.0", port=3939, use_reloader=False)
    finally:
        AutoTaskService.stop_worker()