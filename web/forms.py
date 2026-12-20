"""Server-side forms; CSRF enabled by Flask-WTF."""

from flask_wtf import FlaskForm
from wtforms import FloatField, IntegerField, PasswordField, SelectField, StringField, SubmitField
from wtforms.validators import DataRequired, Length, NumberRange, Regexp

from pcvalue.domain.catalog import BRAND_OPTIONS, CONDITION_OPTIONS, CPU_OPTIONS, GPU_OPTIONS


class RegistrationForm(FlaskForm):  # type: ignore[misc]
    username = StringField(
        "Логин",
        validators=[
            DataRequired(),
            Length(min=3, max=40),
            Regexp(r"^[a-zA-Z0-9_]+$", message="Используй латиницу, цифры и _"),
        ],
    )
    password = PasswordField("Пароль", validators=[DataRequired(), Length(min=8, max=100)])
    submit = SubmitField("Создать аккаунт")


class LoginForm(FlaskForm):  # type: ignore[misc]
    username = StringField("Логин", validators=[DataRequired()])
    password = PasswordField("Пароль", validators=[DataRequired()])
    submit = SubmitField("Войти")


class LogoutForm(FlaskForm):  # type: ignore[misc]
    submit = SubmitField("Выход")


class EstimateForm(FlaskForm):  # type: ignore[misc]
    device_type = SelectField("Устройство", choices=[("desktop", "Системный блок"), ("laptop", "Ноутбук")])
    cpu = SelectField("Процессор", choices=[(x, x) for x in CPU_OPTIONS])
    gpu = SelectField("Видеокарта", choices=[(x, x) for x in GPU_OPTIONS])
    brand = SelectField("Производитель", choices=[(x, x) for x in BRAND_OPTIONS])
    ram_gb = IntegerField(
        "Оперативная память (ГБ)", default=16, validators=[DataRequired(), NumberRange(min=4, max=128)]
    )
    storage_gb = IntegerField(
        "Общий объём накопителей (ГБ)",
        default=512,
        validators=[DataRequired(), NumberRange(min=64, max=8192)],
    )
    age_years = IntegerField("Возраст устройства (лет)", default=2, validators=[NumberRange(min=0, max=15)])
    condition = SelectField("Состояние", choices=list(CONDITION_OPTIONS))
    screen_inches = FloatField("Диагональ (0 для ПК)", default=0.0, validators=[NumberRange(min=0, max=20)])
    submit = SubmitField("Оценить компьютер")
