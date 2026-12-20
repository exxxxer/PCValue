"""Reproducible DEMO training. Synthetic targets are NOT market observations.

For research-grade price predictions, replace with licensed real transaction data
using --csv. Avoid interpreting held-out demo scores as market accuracy.
"""

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from pcvalue.domain.catalog import BRAND_OPTIONS, CPU_OPTIONS, FEATURE_COLUMNS, GPU_OPTIONS

CATEGORIES = ["cpu", "gpu", "brand", "condition"]
NUMERICAL = ["ram_gb", "storage_gb", "age_years", "screen_inches"]


def make_demo_data(rows_per_type: int = 1700) -> pd.DataFrame:
    rng = np.random.default_rng(42)
    results: list[dict[str, object]] = []
    cpu_prices = dict(zip(CPU_OPTIONS, (240, 365, 580, 870, 220, 345, 540, 810, 290), strict=True))
    gpu_prices = dict(zip(GPU_OPTIONS, (0, 110, 230, 290, 335, 475, 665, 280, 370, 160), strict=True))
    for device in ("laptop", "desktop"):
        for _ in range(rows_per_type):
            cpu = str(rng.choice(CPU_OPTIONS, p=[0.1, 0.24, 0.21, 0.03, 0.08, 0.18, 0.11, 0.02, 0.03]))
            gpu = str(rng.choice(GPU_OPTIONS, p=[0.34, 0.07, 0.07, 0.07, 0.09, 0.16, 0.09, 0.04, 0.04, 0.03]))
            brand = str(
                rng.choice(BRAND_OPTIONS if device == "laptop" else ("Custom", "ASUS", "HP", "Dell", "Other"))
            )
            ram = int(rng.choice((4, 8, 16, 32, 64), p=[0.04, 0.24, 0.46, 0.22, 0.04]))
            storage = int(rng.choice((128, 256, 512, 1024, 2048), p=[0.05, 0.17, 0.42, 0.29, 0.07]))
            age = int(rng.integers(0, 9))
            condition = str(rng.choice(("excellent", "good", "fair"), p=[0.30, 0.52, 0.18]))
            screen = float(rng.choice((13.3, 14.0, 15.6, 16.0, 17.3))) if device == "laptop" else 0.0
            base = 125 + cpu_prices[cpu] + gpu_prices[gpu] + ram * 6.7 + storage * 0.135
            base += (145 + (screen - 14) * 34) if device == "laptop" else 45
            if brand == "Apple":
                base *= 1.24
            # Assumptions only: depreciation and condition adjustment are not sourced observations.
            discount = max(0.22, 1 - age * 0.083)
            discount *= {"excellent": 1.0, "good": 0.88, "fair": 0.70}[condition]
            price = max(80, base * discount + float(rng.normal(0, 63)))
            results.append(
                {
                    "device_type": device,
                    "cpu": cpu,
                    "gpu": gpu,
                    "brand": brand,
                    "ram_gb": ram,
                    "storage_gb": storage,
                    "age_years": age,
                    "condition": condition,
                    "screen_inches": screen,
                    "price_eur": round(price, 2),
                }
            )
    return pd.DataFrame(results)


def fit_models(data: pd.DataFrame, output: Path, source: str | dict[str, str]) -> dict[str, object]:
    missing = set(FEATURE_COLUMNS + ["device_type", "price_eur"]) - set(data.columns)
    if missing:
        raise ValueError(f"Не хватает столбцов: {sorted(missing)}")
    output.mkdir(parents=True, exist_ok=True)
    metrics: dict[str, dict[str, float | int]] = {}
    for kind in ("laptop", "desktop"):
        frame = data.loc[data["device_type"] == kind].copy()
        if len(frame) < 40:
            raise ValueError(f"Мало данных по категории {kind}: {len(frame)}")
        x = frame[FEATURE_COLUMNS]
        y = pd.to_numeric(frame["price_eur"], errors="raise")
        if y.isna().any() or (y <= 0).any():
            raise ValueError("Цены должны быть положительными")
        train_x, test_x, train_y, test_y = train_test_split(x, y, test_size=0.2, random_state=42)
        prep = ColumnTransformer(
            [
                ("cats", OneHotEncoder(handle_unknown="ignore"), CATEGORIES),
                ("nums", "passthrough", NUMERICAL),
            ]
        )
        pipe = Pipeline(
            [
                ("features", prep),
                (
                    "regressor",
                    RandomForestRegressor(n_estimators=90, min_samples_leaf=2, random_state=42, n_jobs=-1),
                ),
            ]
        )
        pipe.fit(train_x, train_y)
        estimate = pipe.predict(test_x)
        metrics[kind] = {
            "samples": len(frame),
            "mae_eur": round(float(mean_absolute_error(test_y, estimate)), 2),
            "r2": round(float(r2_score(test_y, estimate)), 3),
        }
        joblib.dump(pipe, output / f"{kind}.joblib", compress=3)
    sources = source if isinstance(source, dict) else {"laptop": source, "desktop": source}
    warning_by_type = {
        kind: (
            "ДЕМО: модель обучена на синтетических примерах. Прогноз не является реальной рыночной оценкой."
            if sources[kind] == "synthetic-demo"
            else "Модель по ценам новых ноутбуков: не учитывает износ, инфляцию и локальный рынок."
            if kind == "laptop"
            else "Модель по предоставленным данным: оценка не гарантирует рыночную цену."
        )
        for kind in ("laptop", "desktop")
    }
    metadata: dict[str, object] = {
        "name": "PCValue RandomForestRegressor",
        "version": "0.1.0",
        "data_source": ("mixed" if sources["laptop"] != sources["desktop"] else sources["laptop"]),
        "data_source_by_type": sources,
        "warning_by_type": warning_by_type,
        "trained_utc": datetime.now(UTC).isoformat(),
        "features": FEATURE_COLUMNS,
        "metrics": metrics,
        "warning": (
            "ДЕМО: модель обучена на синтетических примерах. Прогноз не является реальной рыночной оценкой."
            if source == "synthetic-demo"
            else "Оценка по предоставленному датасету. Актуальные цены могут отличаться."
        ),
    }
    (output / "metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return metadata


def main() -> None:
    parser = argparse.ArgumentParser(description="Обучение двух моделей PCValue")
    parser.add_argument("--csv", type=Path, help="Локальный проверенный CSV с price_eur")
    parser.add_argument(
        "--laptop-csv", type=Path, help="Нормализованный CSV реальных НОВЫХ ноутбуков; десктоп остаётся демо"
    )
    parser.add_argument("--output", type=Path, default=Path("models"))
    args = parser.parse_args()
    if args.csv and args.laptop_csv:
        parser.error("Используй либо --csv, либо --laptop-csv")
    frame = pd.read_csv(args.csv) if args.csv else make_demo_data()
    source: str | dict[str, str] = f"user-provided:{args.csv.name}" if args.csv else "synthetic-demo"
    if args.laptop_csv:
        laptops = pd.read_csv(args.laptop_csv)
        frame = pd.concat([frame.loc[frame.device_type == "desktop"], laptops], ignore_index=True)
        source = {"laptop": f"real-new-laptops:{args.laptop_csv.name}", "desktop": "synthetic-demo"}
    print(json.dumps(fit_models(frame, args.output, source), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
