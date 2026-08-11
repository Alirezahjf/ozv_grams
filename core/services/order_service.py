from flask import current_app
from sqlalchemy import update

from core import db
from core.models import Order, User
from core.services.coin_service import CoinService


class OrderService:

    @staticmethod
    def create_order(user: User, platform: str, target_link: str, total_members: int,
                     target_title: str = None, target_description: str = None) -> Order:
        cost_per_member = current_app.config["COINS_PER_ORDER_MEMBER"]
        reward_per_join = current_app.config["COINS_PER_JOIN"]
        coin_cost = total_members * cost_per_member

        order = Order(
            user_id=user.id,
            platform=platform,
            target_link=target_link,
            target_title=target_title or target_link,
            target_description=target_description or "",
            total_members=total_members,
            coin_cost=coin_cost,
            coins_per_join=reward_per_join,
            status="active"
        )
        db.session.add(order)
        db.session.flush()

        # کسر atomic سکه؛ اگر موجودی کافی نباشد کل تراکنش rollback می‌شود.
        if not CoinService.spend_coins(user, coin_cost, "order_spend", order.id):
            db.session.rollback()
            raise ValueError(
                f"سکه کافی نیست. نیاز: {coin_cost} | موجودی: {user.coins}"
            )
        return order

    @staticmethod
    def pause_order(order: Order):
        order.status = "paused"
        db.session.commit()

    @staticmethod
    def resume_order(order: Order):
        if order.done_members < order.total_members:
            order.status = "active"
            db.session.commit()

    @staticmethod
    def cancel_order(order: Order):
        remaining = order.total_members - order.done_members
        cost_per_member = order.coin_cost // order.total_members if order.total_members > 0 else 0
        refund = remaining * cost_per_member
        if refund > 0:
            CoinService.refund_coins(order.user, refund, order.id)
        order.status = "cancelled"
        db.session.commit()

    @staticmethod
    def complete_one(order: Order):
        result = db.session.execute(
            update(Order)
            .where(Order.id == order.id)
            .where(Order.done_members < Order.total_members)
            .values(done_members=Order.done_members + 1)
        )
        if result.rowcount == 0:
            db.session.commit()
            return False

        db.session.refresh(order)
        if order.done_members >= order.total_members:
            order.status = "completed"
        db.session.commit()
        return True

    @staticmethod
    def get_active_orders(platform: str = None, exclude_user_id: int = None):
        q = Order.query.filter_by(status="active")
        if platform:
            q = q.filter_by(platform=platform)
        if exclude_user_id:
            q = q.filter(Order.user_id != exclude_user_id)
        return q.order_by(Order.created_at.asc()).all()