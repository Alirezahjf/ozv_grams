from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_migrate import Migrate

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()
limiter = Limiter(key_func=get_remote_address)
migrate = Migrate()


def create_app(config_class=None):
    app = Flask(
        __name__,
        template_folder="../templates",
        static_folder="../static"
    )

    if config_class is None:
        from config import Config
        config_class = Config

    app.config.from_object(config_class)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)
    migrate.init_app(app, db)

    login_manager.login_view = "auth_routes.login"
    login_manager.login_message = "لطفاً ابتدا وارد شوید."
    login_manager.login_message_category = "warning"

    from core.routes.main import main_bp
    from core.routes.auth_routes import auth_bp
    from core.routes.dashboard import dashboard_bp
    from core.routes.orders import orders_bp
    from core.routes.tasks import tasks_bp
    from core.routes.tickets import tickets_bp
    from core.routes.admin import admin_bp
    from core.routes.api import api_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(dashboard_bp, url_prefix="/dashboard")
    app.register_blueprint(orders_bp, url_prefix="/orders")
    app.register_blueprint(tasks_bp, url_prefix="/tasks")
    app.register_blueprint(tickets_bp, url_prefix="/tickets")
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(api_bp, url_prefix="/api")

    with app.app_context():
        from core import models  # noqa
        db.create_all()
        _create_admin_if_not_exists(app)
        _load_settings_into_config(app)

    # ثبت پلتفرم‌ها — اگر وابستگیِ یک پلتفرم نصب نباشد، بقیه بدون خطا فعال می‌مانند.
    _register_platforms(app)

    _register_security_middleware(app)

    return app


def _register_platforms(app):
    import importlib
    from platforms.manager import PlatformManager

    app.platform_manager = PlatformManager()
    candidates = [
        ("platforms.bale", "BalePlatform"),
        ("platforms.rubika", "RubikaPlatform"),
        ("platforms.rubino", "RubinoPlatform"),
        ("platforms.telegram", "TelegramPlatform"),
    ]
    for module_name, class_name in candidates:
        try:
            module = importlib.import_module(module_name)
            platform_cls = getattr(module, class_name)
            app.platform_manager.register(platform_cls())
        except Exception as exc:  # وابستگی نصب نیست یا خطای بارگذاری
            app.logger.warning("پلتفرم %s ثبت نشد: %s", module_name, exc)


def _register_security_middleware(app):
    """هدرهای امنیتی و مسیر سلامت."""

    @app.after_request
    def _set_security_headers(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        resp.headers.setdefault("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
        resp.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data:; "
            "style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; "
            "frame-ancestors 'self'",
        )
        if app.config.get("SESSION_COOKIE_SECURE"):
            resp.headers.setdefault(
                "Strict-Transport-Security",
                "max-age=63072000; includeSubDomains",
            )
        return resp

    @app.route("/healthz")
    def healthz():
        return {"status": "ok"}


def _load_settings_into_config(app):
    """تنظیمات ماندگارِ ادمین را از DB در config بارگذاری می‌کند."""
    from core.models import Setting

    int_keys = ["COINS_PER_JOIN", "COINS_PER_ORDER_MEMBER", "COIN_PRICE_TOMAN"]
    str_keys = ["CARD_NUMBER", "CARD_HOLDER"]
    for key in int_keys:
        value = Setting.get(key)
        if value is not None:
            try:
                app.config[key] = int(value)
            except (TypeError, ValueError):
                pass
    for key in str_keys:
        value = Setting.get(key)
        if value is not None:
            app.config[key] = value


def _create_admin_if_not_exists(app):
    from core.models import User
    admin = User.query.filter_by(username=app.config["ADMIN_USERNAME"]).first()
    if not admin:
        admin = User(
            username=app.config["ADMIN_USERNAME"],
            is_admin=True
        )
        admin.set_password(app.config["ADMIN_PASSWORD"])
        db.session.add(admin)
        db.session.commit()