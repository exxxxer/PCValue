"""Unified feature vocabulary for both models and the UI."""

CPU_OPTIONS: tuple[str, ...] = (
    "Intel Core i3",
    "Intel Core i5",
    "Intel Core i7",
    "Intel Core i9",
    "AMD Ryzen 3",
    "AMD Ryzen 5",
    "AMD Ryzen 7",
    "AMD Ryzen 9",
    "Other",
)
GPU_OPTIONS: tuple[str, ...] = (
    "Integrated",
    "GTX 1650",
    "RTX 3050",
    "RTX 3060",
    "RTX 4050",
    "RTX 4060",
    "RTX 4070",
    "Radeon RX 6600",
    "Radeon RX 7600",
    "Other",
)
BRAND_OPTIONS: tuple[str, ...] = ("ASUS", "Lenovo", "HP", "Dell", "MSI", "Acer", "Apple", "Custom", "Other")
CONDITION_OPTIONS: tuple[tuple[str, str], ...] = (
    ("excellent", "Отличное"),
    ("good", "Хорошее"),
    ("fair", "Удовлетворительное"),
)
FEATURE_COLUMNS = ["cpu", "gpu", "brand", "ram_gb", "storage_gb", "age_years", "condition", "screen_inches"]
