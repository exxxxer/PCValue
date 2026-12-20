"""Public FastAPI ML service (model never called directly from Flask)."""

import logging
import os
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from pcvalue.domain.catalog import BRAND_OPTIONS, CPU_OPTIONS, GPU_OPTIONS
from pcvalue.domain.entities import ComputerSpec, ModelResult
from pcvalue.infrastructure.predictor import JoblibModelAdapter
from pcvalue.services.price import PriceService

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("pcvalue.ml_api")


class PredictRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    device_type: Literal["laptop", "desktop"]
    cpu: str
    gpu: str
    brand: str
    ram_gb: int = Field(ge=4, le=128)
    storage_gb: int = Field(ge=64, le=8192)
    age_years: int = Field(ge=0, le=15)
    condition: Literal["excellent", "good", "fair"]
    screen_inches: float = Field(ge=0, le=20)

    @field_validator("cpu", "gpu", "brand")
    @classmethod
    def validate_catalog(cls, value: str, info: object) -> str:
        # Pydantic ValidationInfo has .field_name at runtime.
        field = getattr(info, "field_name", "")
        catalog = {"cpu": CPU_OPTIONS, "gpu": GPU_OPTIONS, "brand": BRAND_OPTIONS}
        if value not in catalog[str(field)]:
            raise ValueError(f"Неизвестное значение поля {field}")
        return value

    @model_validator(mode="after")
    def validate_screen(self) -> "PredictRequest":
        if self.device_type == "desktop" and self.screen_inches != 0:
            raise ValueError("У настольного ПК диагональ равна 0")
        if self.device_type == "laptop" and not (10 <= self.screen_inches <= 20):
            raise ValueError("Диагональ ноутбука: 10–20 дюймов")
        return self


DEMO_RUBLES_PER_EURO = Decimal("100")  # Fixed DEMO multiplier, not a live FX rate.


class PredictResponse(BaseModel):
    predicted_price_rub: Decimal
    currency: Literal["RUB"] = "RUB"
    model_version: str
    data_source: str
    warning: str


@lru_cache(maxsize=1)
def price_service() -> PriceService:
    model_dir = Path(os.environ.get("MODEL_DIR", "models"))
    return PriceService(JoblibModelAdapter(model_dir))


app = FastAPI(
    title="PCValue ML API",
    version="0.1.0",
    description="Оценка стоимости компьютеров. Демоданные явно отмечены.",
)


@app.get("/health")
def health(
    service: Annotated[PriceService, Depends(price_service)],
) -> dict[str, str]:
    _ = service.model_info()
    return {"status": "ok"}


@app.get("/model-info")
def model_info(
    service: Annotated[PriceService, Depends(price_service)],
) -> dict[str, object]:
    info = dict(service.model_info())
    info.update(
        {
            "prediction_currency": "RUB",
            "training_currency": "EUR",
            "demo_conversion": "Фиксированный учебный коэффициент 100 RUB за 1 EUR; не биржевой курс",
        }
    )
    return info


@app.post("/predict", response_model=PredictResponse)
def predict(
    payload: PredictRequest,
    service: Annotated[PriceService, Depends(price_service)],
) -> PredictResponse:
    spec = ComputerSpec(**payload.model_dump())
    try:
        result: ModelResult = service.estimate(spec)
        log.info("prediction device=%s model=%s", spec.device_type, result.model_version)
        # Base models predict in synthetic EUR. Convert numbers, not only the symbol.
        price_rub = (result.amount_eur * DEMO_RUBLES_PER_EURO).quantize(Decimal("0.01"))
        return PredictResponse(
            predicted_price_rub=price_rub,
            model_version=result.model_version,
            data_source=result.data_source,
            warning=result.warning + " Условный пересчёт: 1 € = 100 ₽ (не рыночный курс).",
        )
    except ValueError as exc:
        log.error("prediction error: %s", exc)
        raise HTTPException(status_code=422, detail=str(exc)) from exc
