"""Domain entities independent of web and database frameworks."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Literal

DeviceType = Literal["laptop", "desktop"]
Condition = Literal["excellent", "good", "fair"]


@dataclass(frozen=True, slots=True)
class ComputerSpec:
    device_type: DeviceType
    cpu: str
    gpu: str
    brand: str
    ram_gb: int
    storage_gb: int
    age_years: int
    condition: Condition
    screen_inches: float

    def as_features(self) -> dict[str, str | int | float]:
        return {
            "cpu": self.cpu,
            "gpu": self.gpu,
            "brand": self.brand,
            "ram_gb": self.ram_gb,
            "storage_gb": self.storage_gb,
            "age_years": self.age_years,
            "condition": self.condition,
            "screen_inches": self.screen_inches,
        }


@dataclass(frozen=True, slots=True)
class ModelResult:
    amount_eur: Decimal
    model_version: str
    data_source: str
    warning: str


@dataclass(frozen=True, slots=True)
class PredictionRecord:
    id: int
    user_id: int
    input_data: dict[str, object]
    prediction: Decimal
    created_at: datetime
