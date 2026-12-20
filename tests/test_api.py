from fastapi.testclient import TestClient

from ml_api.main import app

client = TestClient(app)


def payload(kind: str = "desktop") -> dict[str, object]:
    return {
        "device_type": kind,
        "cpu": "Intel Core i7",
        "gpu": "RTX 4060",
        "brand": "ASUS",
        "ram_gb": 32,
        "storage_gb": 1024,
        "age_years": 2,
        "condition": "good",
        "screen_inches": 0 if kind == "desktop" else 15.6,
    }


def test_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_model_info() -> None:
    response = client.get("/model-info")
    assert response.status_code == 200
    assert response.json()["data_source"] == "synthetic-demo"
    assert "laptop" in response.json()["metrics"]
    assert response.json()["prediction_currency"] == "RUB"


def test_laptop_predict() -> None:
    response = client.post("/predict", json=payload("laptop"))
    assert response.status_code == 200, response.text
    assert float(response.json()["predicted_price_rub"]) > 0
    assert "ДЕМО" in response.json()["warning"]


def test_desktop_predict() -> None:
    response = client.post("/predict", json=payload())
    assert response.status_code == 200, response.text
    assert response.json()["currency"] == "RUB"
    assert float(response.json()["predicted_price_rub"]) > 0


def test_screen_mismatch_422() -> None:
    data = payload()
    data["screen_inches"] = 15.6
    assert client.post("/predict", json=data).status_code == 422


def test_ram_validation_422() -> None:
    data = payload()
    data["ram_gb"] = -1
    assert client.post("/predict", json=data).status_code == 422


def test_unexpected_property_422() -> None:
    data = payload()
    data["secret"] = "no"
    assert client.post("/predict", json=data).status_code == 422
