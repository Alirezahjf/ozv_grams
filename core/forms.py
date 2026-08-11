from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, IntegerField, TextAreaField, SelectField
from wtforms.validators import DataRequired, Length, EqualTo, NumberRange, ValidationError
import bleach


class SanitizedMixin:
    def sanitize(self):
        for field in self:
            if isinstance(field.data, str):
                field.data = bleach.clean(field.data.strip())


class RegisterForm(SanitizedMixin, FlaskForm):
    username = StringField("نام کاربری", validators=[
        DataRequired("نام کاربری الزامی است."),
        Length(min=3, max=30, message="نام کاربری باید بین ۳ تا ۳۰ کاراکتر باشد.")
    ])
    password = PasswordField("رمز عبور", validators=[
        DataRequired("رمز عبور الزامی است."),
        Length(min=8, max=128, message="رمز عبور باید حداقل ۸ کاراکتر باشد.")
    ])
    confirm_password = PasswordField("تکرار رمز عبور", validators=[
        DataRequired("تکرار رمز عبور الزامی است."),
        EqualTo("password", message="رمز عبور و تکرار آن یکسان نیست.")
    ])

    def validate_username(self, field):
        import re
        if not re.match(r"^[a-zA-Z0-9_]+$", field.data):
            raise ValidationError("نام کاربری فقط شامل حروف انگلیسی، اعداد و _ باشد.")


class LoginForm(SanitizedMixin, FlaskForm):
    username = StringField("نام کاربری", validators=[DataRequired("نام کاربری الزامی است.")])
    password = PasswordField("رمز عبور", validators=[DataRequired("رمز عبور الزامی است.")])


class BaleLoginForm(SanitizedMixin, FlaskForm):
    phone_number = StringField("شماره موبایل", validators=[
        DataRequired("شماره موبایل الزامی است."),
        Length(min=10, max=15)
    ])


class BaleCodeForm(SanitizedMixin, FlaskForm):
    code = StringField("کد تایید", validators=[
        DataRequired("کد تایید الزامی است."),
        Length(min=4, max=10)
    ])


class NewOrderForm(SanitizedMixin, FlaskForm):
    platform = SelectField("پلتفرم", validators=[DataRequired()])
    target_link = StringField("لینک/آیدی گروه یا کانال", validators=[
        DataRequired("لینک الزامی است."),
        Length(max=500)
    ])
    target_title = StringField("عنوان نمایشی", validators=[
        DataRequired("عنوان الزامی است."),
        Length(max=200)
    ])
    target_description = TextAreaField("توضیحات (دیسکریپشن)", validators=[
        Length(max=500, message="توضیحات حداکثر ۵۰۰ کاراکتر باشد.")
    ])
    total_members = IntegerField("تعداد عضو درخواستی", validators=[
        DataRequired("تعداد عضو الزامی است."),
        NumberRange(min=1, max=10000, message="تعداد باید بین ۱ تا ۱۰,۰۰۰ باشد.")
    ])


class BuyCoinForm(SanitizedMixin, FlaskForm):
    amount_coins = IntegerField("تعداد سکه", validators=[
        DataRequired("تعداد سکه الزامی است."),
        NumberRange(min=10, max=100000, message="حداقل ۱۰ سکه")
    ])
    tracking_code = StringField("شماره پیگیری / کد رهگیری", validators=[
        DataRequired("شماره پیگیری الزامی است."),
        Length(min=4, max=100)
    ])
    card_last_digits = StringField("۴ رقم آخر کارت مبدأ", validators=[
        Length(min=4, max=4, message="دقیقاً ۴ رقم وارد کنید.")
    ])


class TicketForm(SanitizedMixin, FlaskForm):
    subject = StringField("موضوع", validators=[
        DataRequired("موضوع الزامی است."),
        Length(max=200)
    ])
    body = TextAreaField("متن پیام", validators=[
        DataRequired("متن پیام الزامی است."),
        Length(max=2000)
    ])


class TicketReplyForm(SanitizedMixin, FlaskForm):
    body = TextAreaField("پاسخ", validators=[
        DataRequired("متن پاسخ الزامی است."),
        Length(max=2000)
    ])


class AdminCoinForm(FlaskForm):
    amount = IntegerField("مقدار سکه", validators=[
        DataRequired(),
        NumberRange(min=1, max=100000)
    ])


class AdminSettingsForm(FlaskForm):
    coins_per_join = IntegerField("سکه به ازای هر عضویت (پاداش)", validators=[
        DataRequired(), NumberRange(min=1, max=100)
    ])
    coins_per_order_member = IntegerField("سکه به ازای هر عضو (هزینه سفارش)", validators=[
        DataRequired(), NumberRange(min=1, max=100)
    ])
    coin_price_toman = IntegerField("قیمت هر سکه (تومان)", validators=[
        DataRequired(), NumberRange(min=1, max=100000)
    ])
    card_number = StringField("شماره کارت", validators=[
        DataRequired(), Length(max=30)
    ])
    card_holder = StringField("نام صاحب کارت", validators=[
        DataRequired(), Length(max=100)
    ])

class RubikaLoginForm(SanitizedMixin, FlaskForm):
    phone_number = StringField("شماره موبایل", validators=[
        DataRequired("شماره موبایل الزامی است."),
        Length(min=10, max=15)
    ])


class RubikaCodeForm(SanitizedMixin, FlaskForm):
    code = StringField("کد تایید", validators=[
        DataRequired("کد تایید الزامی است."),
        Length(min=4, max=10)
    ])


class TelegramLoginForm(SanitizedMixin, FlaskForm):
    phone_number = StringField("شماره موبایل", validators=[
        DataRequired("شماره موبایل الزامی است."),
        Length(min=10, max=15)
    ])


class TelegramCodeForm(SanitizedMixin, FlaskForm):
    code = StringField("کد تایید", validators=[
        DataRequired("کد تایید الزامی است."),
        Length(min=4, max=10)
    ])


class RubinoOrderForm(SanitizedMixin, FlaskForm):
    """فرم سفارش مخصوص روبینو (فالوور)"""
    target_link = StringField("یوزرنیم پروفایل", validators=[
        DataRequired("یوزرنیم الزامی است."),
        Length(max=200)
    ])
    target_title = StringField("نام نمایشی", validators=[
        DataRequired("نام نمایشی الزامی است."),
        Length(max=200)
    ])
    target_description = TextAreaField("توضیحات", validators=[
        Length(max=500)
    ])
    total_members = IntegerField("تعداد فالوور درخواستی", validators=[
        DataRequired("تعداد الزامی است."),
        NumberRange(min=1, max=10000)
    ])