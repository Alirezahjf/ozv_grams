import asyncio
import json

from flask import Blueprint, render_template, redirect, url_for, flash, current_app, jsonify
from flask_login import login_required, current_user

from core.auth import not_banned
from core.models import PlatformAccount, TaskLog
from core.services.task_service import TaskService
from core.services.auto_task_service import AutoTaskService

tasks_bp = Blueprint("tasks", __name__)


@tasks_bp.route("/")
@login_required
@not_banned
def available_tasks():
    platforms = current_app.platform_manager.all()
    tasks_by_platform = {}

    for platform in platforms:
        account = PlatformAccount.query.filter_by(
            user_id=current_user.id,
            platform=platform.name,
            is_active=True
        ).first()

        available = []
        if account:
            available = TaskService.get_available_tasks(current_user, platform.name)

        tasks_by_platform[platform.name] = {
            "display_name": platform.display_name,
            "has_account": account is not None,
            "tasks": available
        }

    auto_setting = AutoTaskService.get_or_create(current_user)

    return render_template("tasks/available_tasks.html",
                           tasks_by_platform=tasks_by_platform,
                           auto_setting=auto_setting)


@tasks_bp.route("/do/<int:order_id>", methods=["POST"])
@login_required
@not_banned
def do_task(order_id):
    from core.models import Order

    order = Order.query.get_or_404(order_id)

    if order.user_id == current_user.id:
        flash("نمی‌توانید در سفارش خودتان شرکت کنید.", "warning")
        return redirect(url_for("tasks.available_tasks"))

    if order.status != "active":
        flash("این سفارش فعال نیست.", "warning")
        return redirect(url_for("tasks.available_tasks"))

    account = PlatformAccount.query.filter_by(
        user_id=current_user.id,
        platform=order.platform,
        is_active=True
    ).first()

    if not account:
        flash("ابتدا اکانت خود را متصل کنید.", "warning")
        return redirect(url_for("dashboard.index"))

    existing = TaskLog.query.filter_by(user_id=current_user.id, order_id=order.id).first()
    if existing:
        flash("شما قبلاً این تسک را انجام داده‌اید.", "warning")
        return redirect(url_for("tasks.available_tasks"))

    try:
        task = TaskService.assign_task(current_user, order)
    except ValueError as e:
        flash(str(e), "danger")
        return redirect(url_for("tasks.available_tasks"))

    platform = current_app.platform_manager.get(order.platform)
    session_data = json.loads(account.session_data)

    try:
        loop = asyncio.new_event_loop()
        result = loop.run_until_complete(
            platform.join_target(session_data, order.target_link)
        )
        loop.close()

        if result.get("success"):
            TaskService.complete_task(task)
            coins = order.coins_per_join
            flash(f"عملیات با موفقیت انجام شد! +{coins} سکه 🪙", "success")
        else:
            TaskService.fail_task(task)
            error = result.get("error", "خطای نامشخص")
            flash(f"خطا: {error}", "danger")

    except Exception as e:
        TaskService.fail_task(task)
        flash(f"خطا: {str(e)}", "danger")

    return redirect(url_for("tasks.available_tasks"))


@tasks_bp.route("/auto/toggle", methods=["POST"])
@login_required
@not_banned
def toggle_auto_task():
    is_enabled = AutoTaskService.toggle(current_user)
    return jsonify({
        "success": True,
        "enabled": is_enabled
    })


@tasks_bp.route("/auto/status")
@login_required
@not_banned
def auto_task_status():
    setting = AutoTaskService.get_or_create(current_user)

    # تعداد تسک‌های موجود
    total_available = 0
    platforms = current_app.platform_manager.all()
    for platform in platforms:
        account = PlatformAccount.query.filter_by(
            user_id=current_user.id,
            platform=platform.name,
            is_active=True
        ).first()
        if account:
            available = TaskService.get_available_tasks(current_user, platform.name)
            total_available += len(available)

    return jsonify({
        "enabled": setting.is_enabled,
        "tasks_completed": setting.tasks_completed,
        "coins_earned": setting.coins_earned,
        "last_run": setting.last_run.strftime("%H:%M:%S") if setting.last_run else "هنوز اجرا نشده",
        "available_tasks": total_available,
        "user_coins": current_user.coins
    })


@tasks_bp.route("/api/list")
@login_required
@not_banned
def api_task_list():
    """لیست تسک‌ها به صورت JSON برای لود خودکار"""
    platforms = current_app.platform_manager.all()
    result = {}

    for platform in platforms:
        account = PlatformAccount.query.filter_by(
            user_id=current_user.id,
            platform=platform.name,
            is_active=True
        ).first()

        tasks = []
        if account:
            available = TaskService.get_available_tasks(current_user, platform.name)
            for order in available:
                tasks.append({
                    "id": order.id,
                    "title": order.target_title,
                    "description": order.target_description or "",
                    "link": order.target_link,
                    "coins": order.coins_per_join,
                    "done": order.done_members,
                    "total": order.total_members,
                    "remaining": order.remaining_members,
                    "percent": order.progress_percent,
                    "platform": order.platform
                })

        result[platform.name] = {
            "display_name": platform.display_name,
            "has_account": account is not None,
            "tasks": tasks
        }

    return jsonify(result)


@tasks_bp.route("/history")
@login_required
@not_banned
def my_tasks():
    tasks = TaskLog.query.filter_by(user_id=current_user.id) \
        .order_by(TaskLog.created_at.desc()).limit(100).all()
    return render_template("tasks/my_tasks.html", tasks=tasks)