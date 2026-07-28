import json
import asyncio
import threading
import time
import logging
from datetime import datetime, timezone

from core import db
from core.models import AutoTaskSetting, PlatformAccount, TaskLog, Order, User
from core.services.task_service import TaskService

log = logging.getLogger(__name__)


class AutoTaskService:
    _worker_thread = None
    _is_running = False
    _app = None

    @staticmethod
    def get_or_create(user: User) -> AutoTaskSetting:
        setting = AutoTaskSetting.query.filter_by(user_id=user.id).first()
        if not setting:
            setting = AutoTaskSetting(user_id=user.id, is_enabled=False)
            db.session.add(setting)
            db.session.commit()
        return setting

    @staticmethod
    def toggle(user: User) -> bool:
        setting = AutoTaskService.get_or_create(user)
        setting.is_enabled = not setting.is_enabled
        db.session.commit()
        return setting.is_enabled

    @staticmethod
    def _do_join(platform, session_data, target_link):
        """اجرای async join در thread جدا"""
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            result = loop.run_until_complete(
                platform.join_target(session_data, target_link)
            )
            loop.close()
            return result
        except Exception as e:
            return {"success": False, "error": str(e)}

    @staticmethod
    def run_for_user(user_id: int, platform_manager) -> dict:
        """اجرای تسک‌های خودکار برای یک کاربر"""
        user = db.session.get(User, user_id)
        if not user:
            return {"done": 0, "errors": 0}

        setting = AutoTaskSetting.query.filter_by(user_id=user.id).first()
        if not setting or not setting.is_enabled:
            return {"done": 0, "errors": 0}

        accounts = PlatformAccount.query.filter_by(
            user_id=user.id, is_active=True
        ).all()

        if not accounts:
            return {"done": 0, "errors": 0}

        done = 0
        errors = 0

        for account in accounts:
            platform = platform_manager.get(account.platform)
            if not platform:
                continue

            # تسک‌های قابل انجام
            done_order_ids = [
                t.order_id for t in
                TaskLog.query.filter_by(user_id=user.id).filter(
                    TaskLog.status.in_(["pending", "success"])
                ).all()
            ]

            q = Order.query.filter_by(status="active", platform=account.platform)
            q = q.filter(Order.user_id != user.id)
            if done_order_ids:
                q = q.filter(~Order.id.in_(done_order_ids))

            available_orders = q.order_by(Order.created_at.asc()).limit(3).all()

            for order in available_orders:
                # چک دوباره
                existing = TaskLog.query.filter_by(
                    user_id=user.id, order_id=order.id
                ).first()
                if existing:
                    continue

                # ساخت تسک
                task = TaskLog(
                    user_id=user.id,
                    order_id=order.id,
                    platform=order.platform,
                    status="pending"
                )
                db.session.add(task)
                db.session.commit()

                # اجرا
                try:
                    session_data = json.loads(account.session_data)
                    result = AutoTaskService._do_join(platform, session_data, order.target_link)

                    if result.get("success"):
                        coins = order.coins_per_join
                        task.status = "success"
                        task.coins_earned = coins
                        task.completed_at = datetime.now(timezone.utc)

                        user.coins += coins
                        from core.models import CoinTransaction
                        tx = CoinTransaction(
                            user_id=user.id,
                            amount=coins,
                            balance_after=user.coins,
                            reason="auto_task_reward",
                            reference_id=task.id
                        )
                        db.session.add(tx)

                        order.done_members += 1
                        if order.done_members >= order.total_members:
                            order.status = "completed"

                        done += 1
                    else:
                        task.status = "failed"
                        errors += 1

                    db.session.commit()

                except Exception as e:
                    task.status = "failed"
                    db.session.commit()
                    errors += 1
                    log.error(f"AutoTask error user={user.id}: {e}")

                # تاخیر بین تسک‌ها
                time.sleep(2)

        # آپدیت آمار
        if done > 0 or errors > 0:
            setting.tasks_completed += done
            setting.coins_earned += sum(
                t.coins_earned for t in
                TaskLog.query.filter_by(user_id=user.id, status="success").all()
            ) - (setting.coins_earned or 0)
            setting.coins_earned = sum(
                t.coins_earned for t in
                TaskLog.query.filter_by(user_id=user.id, status="success").all()
            )
            setting.tasks_completed = TaskLog.query.filter_by(
                user_id=user.id, status="success"
            ).count()
            setting.last_run = datetime.now(timezone.utc)
            db.session.commit()

        return {"done": done, "errors": errors}

    @classmethod
    def start_worker(cls, app):
        """شروع ورکر پس‌زمینه"""
        if cls._is_running:
            return

        cls._app = app
        cls._is_running = True
        cls._worker_thread = threading.Thread(
            target=cls._worker_loop,
            daemon=True,
            name="AutoTaskWorker"
        )
        cls._worker_thread.start()
        log.info("AutoTask worker started")

    @classmethod
    def _worker_loop(cls):
        """حلقه اصلی ورکر"""
        while cls._is_running:
            try:
                with cls._app.app_context():
                    active_settings = AutoTaskSetting.query.filter_by(
                        is_enabled=True
                    ).all()

                    for setting in active_settings:
                        if not cls._is_running:
                            break
                        try:
                            cls.run_for_user(
                                setting.user_id,
                                cls._app.platform_manager
                            )
                        except Exception as e:
                            log.error(f"AutoTask worker error user={setting.user_id}: {e}")
                        time.sleep(1)

            except Exception as e:
                log.error(f"AutoTask worker loop error: {e}")

            # هر 45 ثانیه
            for _ in range(45):
                if not cls._is_running:
                    break
                time.sleep(1)

    @classmethod
    def stop_worker(cls):
        cls._is_running = False
        if cls._worker_thread:
            cls._worker_thread.join(timeout=5)
            cls._worker_thread = None
        log.info("AutoTask worker stopped")