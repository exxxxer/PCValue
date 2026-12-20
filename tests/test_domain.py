from dataclasses import replace
from decimal import Decimal
from pathlib import Path

import pytest

from pcvalue.domain.entities import ComputerSpec, ModelResult
from pcvalue.domain.validation import validate_spec
from pcvalue.infrastructure.predictor import JoblibModelAdapter
from pcvalue.services.price import PriceService


def sample(kind: str = "desktop") -> ComputerSpec:
    return ComputerSpec(
        device_type=kind,
        cpu="AMD Ryzen 5",
        gpu="RTX 3060",
        brand="Custom",
        ram_gb=16,
        storage_gb=512,
        age_years=3,
        condition="good",
        screen_inches=0.0 if kind == "desktop" else 15.6,
    )  # type: ignore[arg-type]


def test_valid_desktop() -> None:
    validate_spec(sample())


def test_valid_laptop() -> None:
    validate_spec(sample("laptop"))


@pytest.mark.parametrize(
    "field,value",
    [
        ("ram_gb", 0),
        ("ram_gb", 129),
        ("age_years", -1),
        ("storage_gb", 12),
        ("gpu", "unknown"),
        ("screen_inches", 14),
    ],
)
def test_reject_invalid(field: str, value: object) -> None:
    with pytest.raises(ValueError):
        validate_spec(replace(sample(), **{field: value}))


def test_real_joblib_model_files_predict_both() -> None:
    service = PriceService(JoblibModelAdapter(Path("models")))
    for kind in ("laptop", "desktop"):
        result = service.estimate(sample(kind))
        assert 10 < result.amount_eur < 10000
        assert "ДЕМО" in result.warning
        assert result.data_source == "synthetic-demo"


def test_service_injects_fake_port() -> None:
    class FakePredictor:
        def predict(self, spec: ComputerSpec) -> ModelResult:
            return ModelResult(Decimal("123.45"), "test", "fixture", "test")

        def info(self) -> dict[str, object]:
            return {"version": "test"}

    service = PriceService(FakePredictor())
    assert service.estimate(sample()).amount_eur == Decimal("123.45")
    assert service.model_info()["version"] == "test"
