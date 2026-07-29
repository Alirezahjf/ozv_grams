import asyncio
import json
from datetime import datetime, timezone

from flask import Blueprint, render_template, redirect, url_for, flash, session, request, current_app
from flask_login import login_user, logout_user, login_required, current_user

from core import db, limiter
from core.models import User, PlatformAccount
from core.forms import (
    RegisterForm, LoginForm,
    BaleLoginForm, BaleCodeForm,
    RubikaLoginForm, RubikaCodeForm,
    TelegramLoginForm, TelegramCodeForm,
)
from core.services.coin_service import CoinService
from core.utils import safe_redirect

auth_bp = Blueprint("auth_routes", __name__)

BONUS_COINS_PER_ACCOUNT = 100


@auth_bp.route("/register", methods=["GET", "POST"])
@limiter.limit("10/minute")
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    form = RegisterForm()
    if form.validate_on_submit():
        form.sanitize()

        if User.query.filter_by(username=form.username.data).first():
            flash("این نام کاربری قبلاً ثبت شده.", "danger")
            return render_template("auth/register.html", form=form)

        user = User(
            username=form.username.data,
            coins=current_app.config.get("INITIAL_COINS", 0)
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()

        flash("ثبت‌نام موفقیت‌آمیز بود. لطفاً وارد شوید.", "success")
        return redirect(url_for("auth_routes.login"))

    return render_template("auth/register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("15/minute")
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    form = LoginForm()
    if form.validate_on_submit():
        form.sanitize()

        user = User.query.filter_by(username=form.username.data).first()
        if user and user.check_password(form.password.data):
            if user.is_banned:
                flash("حساب شما مسدود شده است.", "danger")
                return render_template("auth/login.html", form=form)

            user.last_login = datetime.now(timezone.utc)
            db.session.commit()
            login_user(user, remember=True)
            flash("ورود موفقیت‌آمیز.", "success")

            # redirect امن — جلوی Open Redirect را می‌گیرد
            return safe_redirect(request.args.get("next"))

        flash("نام کاربری یا رمز عبور اشتباه است.", "danger")

    return render_template("auth/login.html", form=form)


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("خروج موفقیت‌آمیز.", "info")
    return redirect(url_for("main.index"))


# ===================== بله =====================

@auth_bp.route("/bale/login", methods=["GET", "POST"])
@login_required
@limiter.limit("5/minute")
def bale_login():
    form = BaleLoginForm()
    if form.validate_on_submit():
        form.sanitize()
        phone = form.phone_number.data.strip()

        platform = current_app.platform_manager.get("bale")
        if not platform:
            flash("پلتفرم بله فعال نیست.", "danger")
            return render_template("auth/bale_login.html", form=form)

        try:
            loop = asyncio.new_event_loop()
            result = loop.run_until_complete(platform.start_auth(phone))
            loop.close()

            session["bale_auth"] = {
                "transaction_hash": result["transaction_hash"],
                "phone_number": result["phone_number"]
            }

            flash("کد تایید ارسال شد.", "success")
            return redirect(url_for("auth_routes.bale_verify"))

        except Exception as e:
            flash(f"خطا: {str(e)}", "danger")

    return render_template("auth/bale_login.html", form=form)


@auth_bp.route("/bale/verify", methods=["GET", "POST"])
@login_required
@limiter.limit("10/minute")
def bale_verify():
    auth_data = session.get("bale_auth")
    if not auth_data:
        flash("ابتدا شماره موبایل را وارد کنید.", "warning")
        return redirect(url_for("auth_routes.bale_login"))

    form = BaleCodeForm()
    if form.validate_on_submit():
        form.sanitize()

        platform = current_app.platform_manager.get("bale")

        try:
            loop = asyncio.new_event_loop()
            result = loop.run_until_complete(
                platform.verify_code(
                    phone_number=auth_data["phone_number"],
                    code=form.code.data,
                    auth_data=auth_data
                )
            )
            loop.close()

            session_data = json.dumps({
                "jwt": result["jwt"],
                "user_id": result["user_id"],
                "name": result.get("name", "")
            })

            is_new = _save_platform_account("bale", auth_data["phone_number"], session_data)
            session.pop("bale_auth", None)

            if is_new:
                CoinService.add_coins(current_user, BONUS_COINS_PER_ACCOUNT, "account_bonus")
                flash(f"اکانت بله متصل شد! 🎉 {BONUS_COINS_PER_ACCOUNT} سکه جایزه!", "success")
            else:
                flash("اکانت بله به‌روزرسانی شد.", "success")

            return redirect(url_for("dashboard.index"))

        except Exception as e:
            flash(f"خطا در تایید کد: {str(e)}", "danger")

    return render_template("auth/bale_verify.html", form=form)


# ===================== روبیکا + روبینو =====================

@auth_bp.route("/rubika/login", methods=["GET", "POST"])
@login_required
@limiter.limit("5/minute")
def rubika_login():
    form = RubikaLoginForm()
    if form.validate_on_submit():
        form.sanitize()
        phone = form.phone_number.data.strip()

        platform = current_app.platform_manager.get("rubika")
        if not platform:
            flash("پلتفرم روبیکا فعال نیست.", "danger")
            return render_template("auth/rubika_login.html", form=form)

        try:
            loop = asyncio.new_event_loop()
            result = loop.run_until_complete(platform.start_auth(phone))
            loop.close()

            session["rubika_auth"] = {
                "phone_code_hash": result["phone_code_hash"],
                "phone_number": result["phone_number"]
            }

            flash("کد تایید ارسال شد.", "success")
            return redirect(url_for("auth_routes.rubika_verify"))

        except Exception as e:
            flash(f"خطا: {str(e)}", "danger")

    return render_template("auth/rubika_login.html", form=form)


@auth_bp.route("/rubika/verify", methods=["GET", "POST"])
@login_required
@limiter.limit("10/minute")
def rubika_verify():
    auth_data = session.get("rubika_auth")
    if not auth_data:
        flash("ابتدا شماره موبایل را وارد کنید.", "warning")
        return redirect(url_for("auth_routes.rubika_login"))

    form = RubikaCodeForm()
    if form.validate_on_submit():
        form.sanitize()

        platform = current_app.platform_manager.get("rubika")

        try:
            loop = asyncio.new_event_loop()
            result = loop.run_until_complete(
                platform.verify_code(
                    phone_number=auth_data["phone_number"],
                    code=form.code.data,
                    auth_data=auth_data
                )
            )
            loop.close()

            # ذخیره سشن روبیکا
            rubika_session = json.dumps({
                "auth": result["auth"],
                "private_key": result["private_key"],
                "user_id": result.get("user_id", ""),
                "name": result.get("name", ""),
                "user": result.get("user", {})
            })

            is_new_rubika = _save_platform_account("rubika", auth_data["phone_number"], rubika_session)

            # خودکار روبینو هم ذخیره شود
            rubino_session = json.dumps({
                "auth": result["auth"],
                "user_id": result.get("user_id", ""),
                "name": result.get("name", "")
            })

            is_new_rubino = _save_platform_account("rubino", auth_data["phone_number"], rubino_session)

            session.pop("rubika_auth", None)

            bonus = 0
            platforms_added = []
            if is_new_rubika:
                bonus += BONUS_COINS_PER_ACCOUNT
                platforms_added.append("روبیکا")
            if is_new_rubino:
                bonus += BONUS_COINS_PER_ACCOUNT
                platforms_added.append("روبینو")

            if bonus > 0:
                CoinService.add_coins(current_user, bonus, "account_bonus")
                flash(
                    f"اکانت {' و '.join(platforms_added)} متصل شد! 🎉 {bonus} سکه جایزه!",
                    "success"
                )
            else:
                flash("اکانت روبیکا و روبینو به‌روزرسانی شد.", "success")

            return redirect(url_for("dashboard.index"))

        except Exception as e:
            flash(f"خطا در تایید کد: {str(e)}", "danger")

    return render_template("auth/rubika_verify.html", form=form)


# ===================== تلگرام =====================

@auth_bp.route("/telegram/login", methods=["GET", "POST"])
@login_required
@limiter.limit("5/minute")
def telegram_login():
    form = TelegramLoginForm()
    if form.validate_on_submit():
        form.sanitize()
        phone = form.phone_number.data.strip()

        platform = current_app.platform_manager.get("telegram")
        if not platform:
            flash("پلتفرم تلگرام فعال نیست.", "danger")
            return render_template("auth/telegram_login.html", form=form)

        try:
            loop = asyncio.new_event_loop()
            result = loop.run_until_complete(platform.start_auth(phone))
            loop.close()

            session["telegram_auth"] = {
                "phone_code_hash": result["phone_code_hash"],
                "phone_number": result["phone_number"],
            }

            flash("کد تایید ارسال شد.", "success")
            return redirect(url_for("auth_routes.telegram_verify"))

        except Exception as e:
            flash(f"خطا: {str(e)}", "danger")

    return render_template("auth/telegram_login.html", form=form)


@auth_bp.route("/telegram/verify", methods=["GET", "POST"])
@login_required
@limiter.limit("10/minute")
def telegram_verify():
    auth_data = session.get("telegram_auth")
    if not auth_data:
        flash("ابتدا شماره موبایل را وارد کنید.", "warning")
        return redirect(url_for("auth_routes.telegram_login"))

    form = TelegramCodeForm()
    if form.validate_on_submit():
        form.sanitize()

        platform = current_app.platform_manager.get("telegram")

        try:
            loop = asyncio.new_event_loop()
            result = loop.run_until_complete(
                platform.verify_code(
                    phone_number=auth_data["phone_number"],
                    code=form.code.data,
                    auth_data=auth_data,
                )
            )
            loop.close()

            session_data = json.dumps({
                "session": result["session"],
                "user_id": result["user_id"],
                "name": result.get("name", ""),
            })

            is_new = _save_platform_account("telegram", auth_data["phone_number"], session_data)
            session.pop("telegram_auth", None)

            if is_new:
                CoinService.add_coins(current_user, BONUS_COINS_PER_ACCOUNT, "account_bonus")
                flash(f"اکانت تلگرام متصل شد! 🎉 {BONUS_COINS_PER_ACCOUNT} سکه جایزه!", "success")
            else:
                flash("اکانت تلگرام به‌روزرسانی شد.", "success")

            return redirect(url_for("dashboard.index"))

        except Exception as e:
            flash(f"خطا در تایید کد: {str(e)}", "danger")

    return render_template("auth/telegram_verify.html", form=form)


# ===================== تابع مشترک =====================

def _save_platform_account(platform: str, phone_number: str, session_data: str) -> bool:
    """ذخیره اکانت پلتفرم - True اگر جدید باشد"""
    existing = PlatformAccount.query.filter_by(
        user_id=current_user.id,
        platform=platform,
        phone_number=phone_number
    ).first()

    if existing:
        existing.session_data = session_data
        existing.is_active = True
        db.session.commit()
        return False
    else:
        account = PlatformAccount(
            user_id=current_user.id,
            platform=platform,
            phone_number=phone_number,
            session_data=session_data,
            is_active=True
        )
        db.session.add(account)
        db.session.commit()
        return True