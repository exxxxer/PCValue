"""Flask form/auth flows; require dev dependencies locally (Docker has them)."""

import pytest

pytest.importorskip("flask")
pytest.importorskip("flask_wtf")
from sqlalchemy import create_engine

from pcvalue.infrastructure.db import Base
from web.app import create_app


@pytest.fixture
def app(tmp_path):  # type: ignore[no-untyped-def]
    path = tmp_path / "test.db"
    url = f"sqlite+pysqlite:///{path}"
    engine = create_engine(url)
    Base.metadata.create_all(engine)
    engine.dispose()
    application = create_app(
        {"TESTING": True, "WTF_CSRF_ENABLED": False, "SECRET_KEY": "test-only-key", "DATABASE_URL": url}
    )
    yield application


def test_registration_and_auth(app):  # type: ignore[no-untyped-def]
    # app pytest fixture provides an isolated on-disk database for each run.
    client = app.test_client()
    assert client.get("/estimate").status_code == 302
    assert (
        client.post(
            "/register", data={"username": "alice", "password": "secure123"}, follow_redirects=True
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/login", data={"username": "alice", "password": "secure123"}, follow_redirects=True
        ).status_code
        == 200
    )
    assert client.get("/history").status_code == 200
    assert client.post("/logout", follow_redirects=True).status_code == 200
    assert client.get("/history").status_code == 302


def test_prediction_saved_via_http_adapter(app, monkeypatch):  # type: ignore[no-untyped-def]
    """The web layer calls an HTTP client rather than importing a sklearn model."""
    import httpx

    class FakeResponse:
        def raise_for_status(self):  # type: ignore[no-untyped-def]
            return None

        def json(self) -> dict[str, object]:
            return {
                "predicted_price_rub": "78910.00",
                "currency": "RUB",
                "model_version": "test",
                "data_source": "synthetic-demo",
                "warning": "ДЕМО: учебные данные",
            }

    class FakeClient:
        def __init__(self, timeout: float):
            self.timeout = timeout

        def __enter__(self):  # type: ignore[no-untyped-def]
            return self

        def __exit__(self, *args):  # type: ignore[no-untyped-def]
            return None

        def post(self, url: str, json: dict[str, object]):  # type: ignore[no-untyped-def]
            assert url.endswith("/predict")
            assert json["device_type"] == "desktop"
            return FakeResponse()

    monkeypatch.setattr(httpx, "Client", FakeClient)
    client = app.test_client()
    client.post("/register", data={"username": "bob", "password": "secure123"})
    client.post("/login", data={"username": "bob", "password": "secure123"})
    resp = client.post(
        "/estimate",
        data={
            "device_type": "desktop",
            "cpu": "Intel Core i7",
            "gpu": "RTX 4060",
            "brand": "Custom",
            "ram_gb": 16,
            "storage_gb": 512,
            "age_years": 2,
            "condition": "good",
            "screen_inches": 0,
        },
    )
    assert resp.status_code == 200
    assert "78 910" in resp.get_data(as_text=True)
    history_html = client.get("/history").get_data(as_text=True)
    assert "78 910" in history_html
    assert "₽" in history_html
