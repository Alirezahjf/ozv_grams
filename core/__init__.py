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

    # ثبت پلتفرم‌ها
    from platforms.manager import PlatformManager
    app.platform_manager = PlatformManager()

    from platforms.bale import BalePlatform
    from platforms.rubika import RubikaPlatform
    from platforms.rubino import RubinoPlatform

    app.platform_manager.register(BalePlatform())
    app.platform_manager.register(RubikaPlatform())
    app.platform_manager.register(RubinoPlatform())

    return app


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