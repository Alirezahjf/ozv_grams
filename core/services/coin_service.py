from core import db
from core.models import User, CoinTransaction


class CoinService:

    @staticmethod
    def add_coins(user: User, amount: int, reason: str, reference_id: int = None) -> bool:
        if amount <= 0:
            return False

        user.coins += amount

        tx = CoinTransaction(
            user_id=user.id,
            amount=amount,
            balance_after=user.coins,
            reason=reason,
            reference_id=reference_id
        )
        db.session.add(tx)
        db.session.commit()
        return True

    @staticmethod
    def spend_coins(user: User, amount: int, reason: str, reference_id: int = None) -> bool:
        if amount <= 0 or user.coins < amount:
            return False

        user.coins -= amount

        tx = CoinTransaction(
            user_id=user.id,
            amount=-amount,
            balance_after=user.coins,
            reason=reason,
            reference_id=reference_id
        )
        db.session.add(tx)
        db.session.commit()
        return True

    @staticmethod
    def refund_coins(user: User, amount: int, reference_id: int = None) -> bool:
        return CoinService.add_coins(user, amount, "refund", reference_id)

    @staticmethod
    def get_history(user: User, limit: int = 50):
        return CoinTransaction.query.filter_by(user_id=user.id) \
            .order_by(CoinTransaction.created_at.desc()) \
            .limit(limit).all()