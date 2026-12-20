from collections.abc import Sequence

from pcvalue.domain.entities import PredictionRecord
from pcvalue.domain.ports import HistoryPort


class HistoryService:
    def __init__(self, history: HistoryPort) -> None:
        self._history = history

    def save(self, user_id: int, data: dict[str, object], predicted_eur: float) -> None:
        self._history.add(user_id, data, predicted_eur)

    def list_for(self, user_id: int) -> Sequence[PredictionRecord]:
        return self._history.for_user(user_id)
