"""Normalize the public Laptop Price dataset format (used only with permission).

Input: laptops.csv from alexeygrigorev/datasets (Spanish laptop retail listings).
Columns: Laptop,Status,Brand,Model,CPU,RAM,Storage,Storage type,GPU,Screen,Touch,Final Price.
The dataset does NOT establish used-device depreciation or Russian prices.
"""

import argparse
import re
from pathlib import Path

import pandas as pd

from pcvalue.domain.catalog import BRAND_OPTIONS, GPU_OPTIONS


def cpu_family(value: object) -> str:
    text = str(value).lower()
    if "ryzen" in text:
        for number in (9, 7, 5, 3):
            if re.search(rf"ryzen\s*{number}", text):
                return f"AMD Ryzen {number}"
    for number in (9, 7, 5, 3):
        if re.search(rf"(?:core\s*i{number}|\bi{number}\b)", text):
            return f"Intel Core i{number}"
    return "Other"


def gpu_family(value: object) -> str:
    text = str(value or "").upper().replace(" ", "")
    if text in ("", "NAN", "NONE") or any(s in text for s in ("INTEL", "INTEGRATED", "IRIS", "UHD")):
        return "Integrated"
    for name in GPU_OPTIONS:
        if name != "Other" and name != "Integrated" and name.replace(" ", "").upper() in text:
            return name
    return "Other"


def normalize_laptops(input_csv: Path) -> pd.DataFrame:
    raw = pd.read_csv(input_csv)
    required = {"CPU", "GPU", "Brand", "RAM", "Storage", "Screen", "Final Price"}
    if missing := required - set(raw.columns):
        raise ValueError(f"Не хватает колонок: {sorted(missing)}")
    frame = pd.DataFrame()
    frame["device_type"] = ["laptop"] * len(raw)
    frame["cpu"] = raw["CPU"].map(cpu_family)
    frame["gpu"] = raw["GPU"].map(gpu_family)
    frame["brand"] = raw["Brand"].map(
        lambda v: next((b for b in BRAND_OPTIONS if b.casefold() == str(v).casefold()), "Other")
    )
    frame["ram_gb"] = pd.to_numeric(raw["RAM"], errors="coerce")
    frame["storage_gb"] = pd.to_numeric(raw["Storage"], errors="coerce")
    frame["screen_inches"] = pd.to_numeric(raw["Screen"], errors="coerce")
    frame["age_years"] = [0] * len(raw)  # Not observed: cannot infer age.
    frame["condition"] = ["excellent"] * len(raw)  # Not observed: new-device baseline only.
    frame["price_eur"] = pd.to_numeric(raw["Final Price"], errors="coerce")
    frame = frame.dropna().loc[
        lambda d: (
            (d.price_eur > 0) & (d.ram_gb >= 4) & (d.storage_gb >= 64) & (d.screen_inches.between(10, 20))
        )
    ]
    return frame.reset_index(drop=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("data/laptops_normalized.csv"))
    args = parser.parse_args()
    result = normalize_laptops(args.input)
    args.output.parent.mkdir(exist_ok=True, parents=True)
    result.to_csv(args.output, index=False)
    print(f"Сохранено {len(result)} ноутбуков. Только НОВЫЕ; возраст и износ не измерялись.")


if __name__ == "__main__":
    main()
