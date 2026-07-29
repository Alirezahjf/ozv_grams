from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import current_user

from core import db
from core.auth import admin_required
from core.models import User, Order, Ticket, TaskLog, PaymentRequest, Setting
from core.forms import AdminCoinForm, TicketReplyForm, AdminSettingsForm
from core.services.coin_service import CoinService
from core.services.ticket_service import TicketService
from core.services.order_service import OrderService
from core.services.payment_service import PaymentService

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/")
@admin_required
def dashboard():
    stats = {
        "total_users": User.query.count(),
        "total_orders": Order.query.count(),
        "active_orders": Order.query.filter_by(status="active").count(),
        "open_tickets": Ticket.query.filter_by(status="open").count(),
        "total_tasks": TaskLog.query.filter_by(status="success").count(),
        "pending_payments": PaymentRequest.query.filter_by(status="pending").count(),
    }
    return render_template("admin/dashboard.html", stats=stats)


@admin_bp.route("/users")
@admin_required
def users():
    page = request.args.get("page", 1, type=int)
    users_list = User.query.order_by(User.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    return render_template("admin/users.html", users=users_list)


@admin_bp.route("/users/<int:user_id>/ban", methods=["POST"])
@admin_required
def ban_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.is_admin:
        flash("نمی‌توان ادمین را مسدود کرد.", "danger")
    else:
        user.is_banned = not user.is_banned
        db.session.commit()
        status = "مسدود" if user.is_banned else "رفع مسدودیت"
        flash(f"کاربر {user.username} {status} شد.", "info")
    return redirect(url_for("admin.users"))


@admin_bp.route("/users/<int:user_id>/coins", methods=["GET", "POST"])
@admin_required
def manage_coins(user_id):
    user = User.query.get_or_404(user_id)
    form = AdminCoinForm()

    if form.validate_on_submit():
        action = request.form.get("action")
        amount = form.amount.data

        if action == "add":
            CoinService.add_coins(user, amount, "admin_add")
            flash(f"{amount} سکه به {user.username} اضافه شد.", "success")
        elif action == "remove":
            if user.coins >= amount:
                CoinService.spend_coins(user, amount, "admin_remove")
                flash(f"{amount} سکه از {user.username} کسر شد.", "success")
            else:
                flash("موجودی کافی نیست.", "danger")

        return redirect(url_for("admin.manage_coins", user_id=user.id))

    return render_template("admin/manage_coins.html", user=user, form=form)


@admin_bp.route("/orders")
@admin_required
def orders():
    page = request.args.get("page", 1, type=int)
    status_filter = request.args.get("status", "")
    q = Order.query
    if status_filter:
        q = q.filter_by(status=status_filter)
    orders_list = q.order_by(Order.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    return render_template("admin/orders.html", orders=orders_list, status_filter=status_filter)


@admin_bp.route("/orders/<int:order_id>/cancel", methods=["POST"])
@admin_required
def admin_cancel_order(order_id):
    order = Order.query.get_or_404(order_id)
    if order.status == "active":
        OrderService.cancel_order(order)
        flash(f"سفارش #{order.id} لغو شد.", "info")
    return redirect(url_for("admin.orders"))


@admin_bp.route("/payments")
@admin_required
def payments():
    status_filter = request.args.get("status", "pending")
    q = PaymentRequest.query
    if status_filter:
        q = q.filter_by(status=status_filter)
    payments_list = q.order_by(PaymentRequest.created_at.desc()).all()
    return render_template("admin/payments.html", payments=payments_list, status_filter=status_filter)


@admin_bp.route("/payments/<int:payment_id>/approve", methods=["POST"])
@admin_required
def approve_payment(payment_id):
    payment = PaymentRequest.query.get_or_404(payment_id)
    try:
        PaymentService.approve(payment, admin_note="تایید شد")
        flash(f"پرداخت #{payment.id} تایید شد. {payment.amount_coins} سکه اضافه شد.", "success")
    except ValueError as e:
        flash(str(e), "danger")
    return redirect(url_for("admin.payments"))


@admin_bp.route("/payments/<int:payment_id>/reject", methods=["POST"])
@admin_required
def reject_payment(payment_id):
    payment = PaymentRequest.query.get_or_404(payment_id)
    try:
        PaymentService.reject(payment, admin_note="رد شد")
        flash(f"پرداخت #{payment.id} رد شد.", "warning")
    except ValueError as e:
        flash(str(e), "danger")
    return redirect(url_for("admin.payments"))


@admin_bp.route("/tickets")
@admin_required
def tickets():
    page = request.args.get("page", 1, type=int)
    status_filter = request.args.get("status", "open")
    q = Ticket.query
    if status_filter:
        q = q.filter_by(status=status_filter)
    tickets_list = q.order_by(Ticket.updated_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    return render_template("admin/tickets.html", tickets=tickets_list, status_filter=status_filter)


@admin_bp.route("/tickets/<int:ticket_id>", methods=["GET", "POST"])
@admin_required
def admin_ticket_detail(ticket_id):
    ticket = Ticket.query.get_or_404(ticket_id)
    form = TicketReplyForm()

    if form.validate_on_submit():
        form.sanitize()
        TicketService.reply(
            ticket=ticket,
            sender_id=current_user.id,
            body=form.body.data,
            is_admin=True
        )
        flash("پاسخ ارسال شد.", "success")
        return redirect(url_for("admin.admin_ticket_detail", ticket_id=ticket.id))

    messages = ticket.messages.all()
    return render_template("admin/ticket_detail.html",
                           ticket=ticket, messages=messages, form=form)


@admin_bp.route("/tickets/<int:ticket_id>/close", methods=["POST"])
@admin_required
def close_ticket(ticket_id):
    ticket = Ticket.query.get_or_404(ticket_id)
    TicketService.close_ticket(ticket)
    flash("تیکت بسته شد.", "info")
    return redirect(url_for("admin.tickets"))


@admin_bp.route("/settings", methods=["GET", "POST"])
@admin_required
def settings():
    form = AdminSettingsForm()

    if request.method == "GET":
        form.coins_per_join.data = Setting.get_int("COINS_PER_JOIN", current_app.config["COINS_PER_JOIN"])
        form.coins_per_order_member.data = Setting.get_int("COINS_PER_ORDER_MEMBER", current_app.config["COINS_PER_ORDER_MEMBER"])
        form.coin_price_toman.data = Setting.get_int("COIN_PRICE_TOMAN", current_app.config["COIN_PRICE_TOMAN"])
        form.card_number.data = Setting.get("CARD_NUMBER", current_app.config["CARD_NUMBER"])
        form.card_holder.data = Setting.get("CARD_HOLDER", current_app.config["CARD_HOLDER"])

    if form.validate_on_submit():
        # تنظیمات هم در DB ماندگار می‌شود و هم در config جاری اعمال می‌شود.
        updates = {
            "COINS_PER_JOIN": form.coins_per_join.data,
            "COINS_PER_ORDER_MEMBER": form.coins_per_order_member.data,
            "COIN_PRICE_TOMAN": form.coin_price_toman.data,
            "CARD_NUMBER": form.card_number.data,
            "CARD_HOLDER": form.card_holder.data,
        }
        for key, value in updates.items():
            Setting.set(key, value)
            current_app.config[key] = value
        flash("تنظیمات ذخیره شد.", "success")
        return redirect(url_for("admin.settings"))

    return render_template("admin/settings.html", form=form)