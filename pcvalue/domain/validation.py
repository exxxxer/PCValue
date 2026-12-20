from pcvalue.domain.catalog import BRAND_OPTIONS, CPU_OPTIONS, GPU_OPTIONS
from pcvalue.domain.entities import ComputerSpec


def validate_spec(spec: ComputerSpec) -> None:
    if spec.device_type not in ("desktop", "laptop"):
        raise ValueError("Выберите тип устройства")
    if spec.cpu not in CPU_OPTIONS or spec.gpu not in GPU_OPTIONS or spec.brand not in BRAND_OPTIONS:
        raise ValueError("Выбраны неизвестные комплектующие")
    if spec.condition not in ("excellent", "good", "fair"):
        raise ValueError("Укажите допустимое состояние")
    if not (4 <= spec.ram_gb <= 128 and 64 <= spec.storage_gb <= 8192):
        raise ValueError("Недопустимая конфигурация памяти")
    if not 0 <= spec.age_years <= 15:
        raise ValueError("Возраст устройства должен быть от 0 до 15 лет")
    if spec.device_type == "desktop" and spec.screen_inches != 0:
        raise ValueError("Для настольного ПК диагональ должна быть 0")
    if spec.device_type == "laptop" and not (10 <= spec.screen_inches <= 20):
        raise ValueError("Диагональ ноутбука должна быть от 10 до 20 дюймов")
