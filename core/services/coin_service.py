"""سرویس سکه — همه‌ی تغییرات موجودی به‌صورت atomic (check-and-set) انجام می‌شود."""
from sqlalchemy import select, update

from core import db
from core.models import CoinTransaction, User


class CoinService:

    @staticmethod
    def _current_balance(user_id: int) -> int:
        return db.session.execute(
            select(User.coins).where(User.id == user_id)
        ).scalar_one()

    @staticmethod
    def add_coins(user: User, amount: int, reason: str, reference_id: int = None) -> bool:
        if amount <= 0:
            return False

        # atomic: UPDATE users SET coins = coins + amount WHERE id = ...
        db.session.execute(
            update(User)
            .where(User.id == user.id)
            .values(coins=User.coins + amount)
        )
        balance = CoinService._current_balance(user.id)

        db.session.add(CoinTransaction(
            user_id=user.id,
            amount=amount,
            balance_after=balance,
            reason=reason,
            reference_id=reference_id,
        ))
        db.session.commit()
        user.coins = balance  # همگام‌سازی شیء در حافظه
        return True

    @staticmethod
    def spend_coins(user: User, amount: int, reason: str, reference_id: int = None) -> bool:
        if amount <= 0:
            return False

        # atomic check-and-set: فقط اگر موجودی کافی باشد کسر می‌شود.
        # شرط coins >= amount در WHERE جلوی Double-Spend در دسترسی هم‌زمان را می‌گیرد.
        result = db.session.execute(
            update(User)
            .where(User.id == user.id)
            .where(User.coins >= amount)
            .values(coins=User.coins - amount)
        )
        if result.rowcount == 0:
            db.session.rollback()
            return False

        balance = CoinService._current_balance(user.id)
        db.session.add(CoinTransaction(
            user_id=user.id,
            amount=-amount,
            balance_after=balance,
            reason=reason,
            reference_id=reference_id,
        ))
        db.session.commit()
        user.coins = balance
        return True

    @staticmethod
    def refund_coins(user: User, amount: int, reference_id: int = None) -> bool:
        return CoinService.add_coins(user, amount, "refund", reference_id)

    @staticmethod
    def get_history(user: User, limit: int = 50):
        return CoinTransaction.query.filter_by(user_id=user.id) \
            .order_by(CoinTransaction.created_at.desc()) \
            .limit(limit).all()
