from flask import Blueprint, render_template, redirect, url_for, flash, current_app, request
from flask_login import login_required, current_user

from core import db
from core.auth import not_banned
from core.forms import NewOrderForm
from core.models import Order
from core.services.order_service import OrderService

orders_bp = Blueprint("orders", __name__)


@orders_bp.route("/new", methods=["GET", "POST"])
@login_required
@not_banned
def new_order():
    form = NewOrderForm()
    form.platform.choices = current_app.platform_manager.choices()

    cost_per_member = current_app.config["COINS_PER_ORDER_MEMBER"]

    # پلتفرم انتخاب‌شده فعلی
    selected_platform = request.form.get("platform", form.platform.choices[0][0] if form.platform.choices else "bale")

    if form.validate_on_submit():
        form.sanitize()

        platform = current_app.platform_manager.get(form.platform.data)
        if not platform:
            flash("پلتفرم نامعتبر.", "danger")
            return render_template("orders/new_order.html", form=form,
                                   cost_per_member=cost_per_member, selected_platform=selected_platform)

        if not platform.validate_link(form.target_link.data):
            flash("لینک وارد شده معتبر نیست.", "danger")
            return render_template("orders/new_order.html", form=form,
                                   cost_per_member=cost_per_member, selected_platform=selected_platform)

        try:
            order = OrderService.create_order(
                user=current_user,
                platform=form.platform.data,
                target_link=form.target_link.data,
                total_members=form.total_members.data,
                target_title=form.target_title.data,
                target_description=form.target_description.data
            )
            flash(f"سفارش #{order.id} ایجاد شد. هزینه: {order.coin_cost} سکه", "success")
            return redirect(url_for("orders.my_orders"))
        except ValueError as e:
            flash(str(e), "danger")

    return render_template("orders/new_order.html", form=form,
                           cost_per_member=cost_per_member, selected_platform=selected_platform)


@orders_bp.route("/")
@login_required
@not_banned
def my_orders():
    orders = Order.query.filter_by(user_id=current_user.id) \
        .order_by(Order.created_at.desc()).all()
    return render_template("orders/my_orders.html", orders=orders)


@orders_bp.route("/<int:order_id>")
@login_required
@not_banned
def order_detail(order_id):
    order = Order.query.get_or_404(order_id)
    if order.user_id != current_user.id and not current_user.is_admin:
        flash("دسترسی غیرمجاز.", "danger")
        return redirect(url_for("orders.my_orders"))
    return render_template("orders/order_detail.html", order=order)


@orders_bp.route("/<int:order_id>/pause", methods=["POST"])
@login_required
@not_banned
def pause_order(order_id):
    order = Order.query.get_or_404(order_id)
    if order.user_id != current_user.id:
        flash("دسترسی غیرمجاز.", "danger")
        return redirect(url_for("orders.my_orders"))
    OrderService.pause_order(order)
    flash("سفارش متوقف شد.", "info")
    return redirect(url_for("orders.order_detail", order_id=order.id))


@orders_bp.route("/<int:order_id>/resume", methods=["POST"])
@login_required
@not_banned
def resume_order(order_id):
    order = Order.query.get_or_404(order_id)
    if order.user_id != current_user.id:
        flash("دسترسی غیرمجاز.", "danger")
        return redirect(url_for("orders.my_orders"))
    OrderService.resume_order(order)
    flash("سفارش فعال شد.", "info")
    return redirect(url_for("orders.order_detail", order_id=order.id))


@orders_bp.route("/<int:order_id>/cancel", methods=["POST"])
@login_required
@not_banned
def cancel_order(order_id):
    order = Order.query.get_or_404(order_id)
    if order.user_id != current_user.id:
        flash("دسترسی غیرمجاز.", "danger")
        return redirect(url_for("orders.my_orders"))
    OrderService.cancel_order(order)
    flash("سفارش لغو شد و سکه‌های باقیمانده برگشت داده شد.", "info")
    return redirect(url_for("orders.my_orders"))