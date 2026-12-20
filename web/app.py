"""Flask UI. It communicates with ML ONLY over HTTP via FastAPI."""

import logging
import math
import os
import secrets
from collections.abc import Callable
from functools import wraps
from typing import Any, TypeVar, cast

import httpx
from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from pcvalue.infrastructure.db import SqlAlchemyAccountRepo, SqlAlchemyHistoryRepo, make_session_factory
from pcvalue.services.accounts import AccountService
from pcvalue.services.history import HistoryService
from web.forms import EstimateForm, LoginForm, LogoutForm, RegistrationForm

logger = logging.getLogger("pcvalue.web")
F = TypeVar("F", bound=Callable[..., Any])


def require_login(fn: F) -> F:
    @wraps(fn)
    def decorated(*args: Any, **kwargs: Any) -> Any:
        if "user_id" not in session:
            flash("Сначала войдите в аккаунт", "warning")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)

    return cast(F, decorated)


def create_app(test_config: dict[str, Any] | None = None) -> Flask:
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or secrets.token_urlsafe(32)
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["MAX_CONTENT_LENGTH"] = 512 * 1024
    app.config["ML_API_URL"] = os.environ.get("ML_API_URL", "http://localhost:8000")
    app.config["DATABASE_URL"] = os.environ.get("DATABASE_URL", "sqlite:///pcvalue-dev.db")
    if test_config is not None:
        app.config.update(test_config)
    make_sessions = make_session_factory(str(app.config["DATABASE_URL"]))
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    @app.before_request
    def open_session() -> None:
        g.db = make_sessions()

    @app.teardown_request
    def close_session(error: BaseException | None) -> None:
        db = g.pop("db", None)
        if db is not None:
            if error is not None:
                db.rollback()
            db.close()

    @app.context_processor
    def shared() -> dict[str, object]:
        return {"logout_form": LogoutForm(), "username": session.get("username")}

    @app.get("/")
    def index() -> str:
        return render_template("index.html")

    @app.route("/register", methods=["GET", "POST"])
    def register() -> Any:
        if session.get("user_id"):
            return redirect(url_for("estimate"))
        form = RegistrationForm()
        if form.validate_on_submit():
            try:
                username = str(form.username.data).strip().lower()
                pwd_hash = generate_password_hash(str(form.password.data))
                service = AccountService(SqlAlchemyAccountRepo(g.db))
                service.register(username, pwd_hash)
                logger.info("user registered: %s", username)
                flash("Аккаунт создан. Теперь войдите.", "success")
                return redirect(url_for("login"))
            except (ValueError, IntegrityError):
                g.db.rollback()
                flash("Этот логин уже занят либо введён неверно", "danger")
        return render_template("register.html", form=form)

    @app.route("/login", methods=["GET", "POST"])
    def login() -> Any:
        if session.get("user_id"):
            return redirect(url_for("estimate"))
        form = LoginForm()
        if form.validate_on_submit():
            account = SqlAlchemyAccountRepo(g.db).get_by_username(str(form.username.data).strip().lower())
            if account and check_password_hash(account[1], str(form.password.data)):
                session.clear()
                session["user_id"] = account[0]
                session["username"] = str(form.username.data).strip().lower()
                logger.info("user logged in id=%s", account[0])
                return redirect(url_for("estimate"))
            flash("Неправильный логин или пароль", "danger")
        return render_template("login.html", form=form)

    @app.post("/logout")
    def logout() -> Any:
        form = LogoutForm()
        if not form.validate_on_submit():
            abort(400)
        session.clear()
        flash("Вы вышли из аккаунта", "success")
        return redirect(url_for("index"))

    @app.route("/estimate", methods=["GET", "POST"])
    @require_login
    def estimate() -> Any:
        form = EstimateForm()
        result: dict[str, object] | None = None
        if request.method == "POST" and form.validate_on_submit():
            payload = {
                "device_type": form.device_type.data,
                "cpu": form.cpu.data,
                "gpu": form.gpu.data,
                "brand": form.brand.data,
                "ram_gb": form.ram_gb.data,
                "storage_gb": form.storage_gb.data,
                "age_years": form.age_years.data,
                "condition": form.condition.data,
                "screen_inches": form.screen_inches.data,
            }
            try:
                with httpx.Client(timeout=8.0) as client:
                    response = client.post(
                        str(app.config["ML_API_URL"]).rstrip("/") + "/predict", json=payload
                    )
                response.raise_for_status()
                result = response.json()
                if result["currency"] != "RUB":
                    raise ValueError("Неожиданная валюта ответа ML API")
                # Store currency alongside features so earlier EUR history stays correct.
                stored_payload = {**payload, "currency": "RUB"}
                price_value = result["predicted_price_rub"]

                if isinstance(price_value, bool) or not isinstance(price_value, str | int | float):
                    raise ValueError("ML API вернул некорректную стоимость")

                try:
                    price = float(price_value)
                except ValueError as exc:
                    raise ValueError("ML API вернул некорректную стоимость") from exc

                if not math.isfinite(price) or price < 0:
                    raise ValueError("ML API вернул некорректную стоимость")

                HistoryService(SqlAlchemyHistoryRepo(g.db)).save(
                    int(session["user_id"]),
                    stored_payload,
                    price,
                )
                logger.info("prediction stored user_id=%s", session["user_id"])
            except (httpx.HTTPError, ValueError, KeyError) as exc:
                logger.error("ML API failed: %s", type(exc).__name__)
                flash("Сервис прогнозирования недоступен или данные некорректны", "danger")
        elif request.method == "POST":
            flash("Проверьте значения полей формы", "warning")
        return render_template("estimate.html", form=form, result=result)

    @app.get("/history")
    @require_login
    def history() -> str:
        entries = HistoryService(SqlAlchemyHistoryRepo(g.db)).list_for(int(session["user_id"]))
        return render_template("history.html", entries=entries)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
