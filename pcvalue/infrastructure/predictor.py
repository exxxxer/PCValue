"""Joblib model adapter. Load only project-owned, trusted model files."""

import json
from decimal import Decimal
from pathlib import Path
from typing import Any

import joblib
import pandas as pd

from pcvalue.domain.entities import ComputerSpec, ModelResult


class JoblibModelAdapter:
    def __init__(self, model_dir: Path) -> None:
        metadata_path = model_dir / "metadata.json"
        if not metadata_path.exists():
            raise FileNotFoundError(f"Нет метаданных обученной модели: {metadata_path}")
        self.metadata: dict[str, Any] = json.loads(metadata_path.read_text(encoding="utf-8"))
        self.pipelines = {kind: joblib.load(model_dir / f"{kind}.joblib") for kind in ("laptop", "desktop")}

    def predict(self, spec: ComputerSpec) -> ModelResult:
        features = pd.DataFrame([spec.as_features()])
        predicted = max(1.0, float(self.pipelines[spec.device_type].predict(features)[0]))
        return ModelResult(
            amount_eur=Decimal(f"{predicted:.2f}"),
            model_version=str(self.metadata["version"]),
            data_source=str(
                self.metadata.get("data_source_by_type", {}).get(
                    spec.device_type, self.metadata["data_source"]
                )
            ),
            warning=str(
                self.metadata.get("warning_by_type", {}).get(spec.device_type, self.metadata["warning"])
            ),
        )

    def info(self) -> dict[str, object]:
        return dict(self.metadata)
