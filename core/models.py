from datetime import datetime, timezone

import sqlalchemy as sa
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from core import db, login_manager
from core.utils import encrypt_value, decrypt_value


class EncryptedText(sa.TypeDecorator):
    """ذخیره‌سازی شفافِ رمزنگاری‌شده برای داده‌های حساس (سشن پیام‌رسان‌ها)."""

    impl = sa.Text
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        return encrypt_value(value)

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        try:
            return decrypt_value(value)
        except Exception:
            # سازگاری با داده‌ی قدیمیِ رمزنگاری‌نشده
            return value


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    coins = db.Column(db.Integer, default=0, nullable=False)
    is_admin = db.Column(db.Boolean, default=False, nullable=False)
    is_banned = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    last_login = db.Column(db.DateTime, nullable=True)

    # روابط
    platform_accounts = db.relationship("PlatformAccount", backref="user", lazy="dynamic",
                                         cascade="all, delete-orphan")
    orders = db.relationship("Order", backref="user", lazy="dynamic", cascade="all, delete-orphan")
    tasks_done = db.relationship("TaskLog", backref="user", lazy="dynamic", cascade="all, delete-orphan")
    coin_transactions = db.relationship("CoinTransaction", backref="user", lazy="dynamic",
                                         cascade="all, delete-orphan")
    tickets = db.relationship("Ticket", backref="user", lazy="dynamic", cascade="all, delete-orphan")
    payment_requests = db.relationship("PaymentRequest", backref="user", lazy="dynamic",
                                        cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def has_active_account(self, platform: str) -> bool:
        return PlatformAccount.query.filter_by(
            user_id=self.id, platform=platform, is_active=True
        ).first() is not None


class PlatformAccount(db.Model):
    __tablename__ = "platform_accounts"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    platform = db.Column(db.String(30), nullable=False, index=True)
    phone_number = db.Column(db.String(30), nullable=False)
    session_data = db.Column(EncryptedText, nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        db.UniqueConstraint("user_id", "platform", "phone_number", name="uq_user_platform_phone"),
    )


class Order(db.Model):
    __tablename__ = "orders"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    platform = db.Column(db.String(30), nullable=False, index=True)
    target_link = db.Column(db.String(500), nullable=False)
    target_title = db.Column(db.String(200), nullable=True)
    target_description = db.Column(db.Text, nullable=True)
    total_members = db.Column(db.Integer, nullable=False)
    done_members = db.Column(db.Integer, default=0, nullable=False)
    coin_cost = db.Column(db.Integer, nullable=False)
    coins_per_join = db.Column(db.Integer, nullable=False, default=3)
    status = db.Column(db.String(20), default="active", nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    task_logs = db.relationship("TaskLog", backref="order", lazy="dynamic", cascade="all, delete-orphan")

    @property
    def progress_percent(self):
        if self.total_members == 0:
            return 0
        return int((self.done_members / self.total_members) * 100)

    @property
    def remaining_members(self):
        return self.total_members - self.done_members


class TaskLog(db.Model):
    __tablename__ = "task_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False)
    platform = db.Column(db.String(30), nullable=False)
    status = db.Column(db.String(20), default="pending", nullable=False)
    coins_earned = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    completed_at = db.Column(db.DateTime, nullable=True)

    __table_args__ = (
        db.UniqueConstraint("user_id", "order_id", name="uq_user_order"),
    )


class CoinTransaction(db.Model):
    __tablename__ = "coin_transactions"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    amount = db.Column(db.Integer, nullable=False)
    balance_after = db.Column(db.Integer, nullable=False)
    reason = db.Column(db.String(100), nullable=False)
    reference_id = db.Column(db.Integer, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class PaymentRequest(db.Model):
    """درخواست خرید سکه با کارت به کارت"""
    __tablename__ = "payment_requests"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    amount_coins = db.Column(db.Integer, nullable=False)
    amount_toman = db.Column(db.Integer, nullable=False)
    tracking_code = db.Column(db.String(100), nullable=False)
    card_last_digits = db.Column(db.String(4), nullable=True)
    status = db.Column(db.String(20), default="pending", nullable=False, index=True)
    # pending, approved, rejected
    admin_note = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    reviewed_at = db.Column(db.DateTime, nullable=True)

    @property
    def status_display(self):
        return {
            "pending": "در انتظار بررسی ⏳",
            "approved": "تایید شده ✅",
            "rejected": "رد شده ❌"
        }.get(self.status, self.status)


class Ticket(db.Model):
    __tablename__ = "tickets"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    subject = db.Column(db.String(200), nullable=False)
    status = db.Column(db.String(20), default="open", nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    messages = db.relationship("TicketMessage", backref="ticket", lazy="dynamic",
                                cascade="all, delete-orphan", order_by="TicketMessage.created_at")


class TicketMessage(db.Model):
    __tablename__ = "ticket_messages"

    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(db.Integer, db.ForeignKey("tickets.id"), nullable=False)
    sender_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    is_admin = db.Column(db.Boolean, default=False, nullable=False)
    body = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    sender = db.relationship("User", foreign_keys=[sender_id])

class AutoTaskSetting(db.Model):
    """تنظیمات تسک خودکار هر کاربر"""
    __tablename__ = "auto_task_settings"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, unique=True)
    is_enabled = db.Column(db.Boolean, default=False, nullable=False)
    tasks_completed = db.Column(db.Integer, default=0, nullable=False)
    coins_earned = db.Column(db.Integer, default=0, nullable=False)
    last_run = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    user = db.relationship("User", backref=db.backref("auto_task", uselist=False))


class Setting(db.Model):
    """تنظیمات پویای سامانه که توسط ادمین تغییر می‌کند و در DB ماندگار است."""
    __tablename__ = "settings"

    key = db.Column(db.String(100), primary_key=True)
    value = db.Column(db.String(255), nullable=False)

    @staticmethod
    def get(key: str, default=None):
        row = db.session.get(Setting, key)
        return row.value if row else default

    @staticmethod
    def get_int(key: str, default: int) -> int:
        try:
            return int(Setting.get(key, default))
        except (TypeError, ValueError):
            return default

    @staticmethod
    def set(key: str, value) -> None:
        row = db.session.get(Setting, key)
        if row:
            row.value = str(value)
        else:
            db.session.add(Setting(key=key, value=str(value)))
        db.session.commit()


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))