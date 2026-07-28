from datetime import datetime, timezone

from core import db
from core.models import PaymentRequest, User
from core.services.coin_service import CoinService


class PaymentService:

    @staticmethod
    def create_request(user: User, amount_coins: int, amount_toman: int,
                       tracking_code: str, card_last_digits: str = None) -> PaymentRequest:
        payment = PaymentRequest(
            user_id=user.id,
            amount_coins=amount_coins,
            amount_toman=amount_toman,
            tracking_code=tracking_code,
            card_last_digits=card_last_digits,
            status="pending"
        )
        db.session.add(payment)
        db.session.commit()
        return payment

    @staticmethod
    def approve(payment: PaymentRequest, admin_note: str = None):
        if payment.status != "pending":
            raise ValueError("این درخواست قبلاً بررسی شده.")

        payment.status = "approved"
        payment.admin_note = admin_note
        payment.reviewed_at = datetime.now(timezone.utc)

        CoinService.add_coins(payment.user, payment.amount_coins, "purchase", payment.id)
        db.session.commit()

    @staticmethod
    def reject(payment: PaymentRequest, admin_note: str = None):
        if payment.status != "pending":
            raise ValueError("این درخواست قبلاً بررسی شده.")

        payment.status = "rejected"
        payment.admin_note = admin_note
        payment.reviewed_at = datetime.now(timezone.utc)
        db.session.commit()

    @staticmethod
    def get_pending():
        return PaymentRequest.query.filter_by(status="pending") \
            .order_by(PaymentRequest.created_at.asc()).all()