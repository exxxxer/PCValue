from decimal import Decimal

from pcvalue.domain.entities import ComputerSpec, ModelResult
from pcvalue.domain.ports import ModelPort
from pcvalue.domain.validation import validate_spec


class PriceService:
    def __init__(self, predictor: ModelPort) -> None:
        self._predictor = predictor

    def estimate(self, spec: ComputerSpec) -> ModelResult:
        validate_spec(spec)
        result = self._predictor.predict(spec)
        if not result.amount_eur.is_finite() or result.amount_eur <= Decimal(0):
            raise ValueError("Модель вернула некорректный результат")
        return result

    def model_info(self) -> dict[str, object]:
        return self._predictor.info()
