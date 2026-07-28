from flask import Blueprint, render_template
from flask_login import current_user

from core.models import Order

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    stats = None
    if current_user.is_authenticated:
        stats = {
            "coins": current_user.coins,
            "orders": Order.query.filter_by(user_id=current_user.id).count(),
            "active_orders": Order.query.filter_by(user_id=current_user.id, status="active").count()
        }
    return render_template("main/index.html", stats=stats)