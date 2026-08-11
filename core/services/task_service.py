from datetime import datetime, timezone

from core import db
from core.models import TaskLog, Order, User
from core.services.coin_service import CoinService
from core.services.order_service import OrderService


class TaskService:

    @staticmethod
    def get_available_tasks(user: User, platform: str):
        """تمام تسک‌های قابل انجام برای کاربر"""
        done_order_ids = [
            t.order_id for t in
            TaskLog.query.filter_by(user_id=user.id).filter(
                TaskLog.status.in_(["pending", "success"])
            ).all()
        ]

        q = Order.query.filter_by(status="active", platform=platform)
        q = q.filter(Order.user_id != user.id)

        if done_order_ids:
            q = q.filter(~Order.id.in_(done_order_ids))

        return q.order_by(Order.created_at.asc()).all()

    @staticmethod
    def get_available_task(user: User, platform: str):
        """اولین تسک قابل انجام"""
        tasks = TaskService.get_available_tasks(user, platform)
        return tasks[0] if tasks else None

    @staticmethod
    def assign_task(user: User, order: Order) -> TaskLog:
        existing = TaskLog.query.filter_by(user_id=user.id, order_id=order.id).first()
        if existing:
            if existing.status == "failed":
                existing.status = "pending"
                existing.coins_earned = 0
                existing.completed_at = None
                db.session.commit()
                return existing
            raise ValueError("این تسک قبلاً به شما اختصاص داده شده.")

        task = TaskLog(
            user_id=user.id,
            order_id=order.id,
            platform=order.platform,
            status="pending"
        )
        db.session.add(task)
        db.session.commit()
        return task

    @staticmethod
    def complete_task(task: TaskLog) -> bool:
        if task.status != "pending":
            return False

        coins = task.order.coins_per_join

        task.status = "success"
        task.coins_earned = coins
        task.completed_at = datetime.now(timezone.utc)

        CoinService.add_coins(task.user, coins, "task_reward", task.id)
        OrderService.complete_one(task.order)

        db.session.commit()
        return True

    @staticmethod
    def fail_task(task: TaskLog):
        task.status = "failed"
        db.session.commit()