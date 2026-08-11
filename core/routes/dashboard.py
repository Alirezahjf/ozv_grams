from flask import Blueprint, render_template, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from sqlalchemy import func

from core import db
from core.auth import not_banned
from core.models import Order, TaskLog, PlatformAccount, CoinTransaction, PaymentRequest
from core.forms import BuyCoinForm
from core.services.payment_service import PaymentService

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
@login_required
@not_banned
def index():
    accounts = PlatformAccount.query.filter_by(user_id=current_user.id, is_active=True).all()
    active_orders = Order.query.filter_by(user_id=current_user.id, status="active").count()
    total_tasks = TaskLog.query.filter_by(user_id=current_user.id, status="success").count()
    total_earned = sum(
        t.coins_earned for t in
        TaskLog.query.filter_by(user_id=current_user.id, status="success").all()
    )

    return render_template("dashboard/index.html",
                           accounts=accounts,
                           active_orders=active_orders,
                           total_tasks=total_tasks,
                           total_earned=total_earned)


@dashboard_bp.route("/coins")
@login_required
@not_banned
def coins():
    transactions = CoinTransaction.query.filter_by(user_id=current_user.id) \
        .order_by(CoinTransaction.created_at.desc()).limit(100).all()
    return render_template("dashboard/coins.html", transactions=transactions)


@dashboard_bp.route("/buy-coins", methods=["GET", "POST"])
@login_required
@not_banned
def buy_coins():
    form = BuyCoinForm()
    card_number = current_app.config["CARD_NUMBER"]
    card_holder = current_app.config["CARD_HOLDER"]
    coin_price = current_app.config["COIN_PRICE_TOMAN"]

    if form.validate_on_submit():
        form.sanitize()
        amount_toman = form.amount_coins.data * coin_price

        payment = PaymentService.create_request(
            user=current_user,
            amount_coins=form.amount_coins.data,
            amount_toman=amount_toman,
            tracking_code=form.tracking_code.data,
            card_last_digits=form.card_last_digits.data
        )

        flash(f"درخواست خرید #{payment.id} ثبت شد. پس از بررسی ادمین، سکه‌ها اضافه می‌شود.", "success")
        return redirect(url_for("dashboard.payment_history"))

    return render_template("dashboard/buy_coins.html",
                           form=form, card_number=card_number,
                           card_holder=card_holder, coin_price=coin_price)


@dashboard_bp.route("/payments")
@login_required
@not_banned
def payment_history():
    payments = PaymentRequest.query.filter_by(user_id=current_user.id) \
        .order_by(PaymentRequest.created_at.desc()).all()
    return render_template("dashboard/payments.html", payments=payments)


@dashboard_bp.route("/profile")
@login_required
@not_banned
def profile():
    accounts = PlatformAccount.query.filter_by(user_id=current_user.id).all()
    return render_template("dashboard/profile.html", accounts=accounts)