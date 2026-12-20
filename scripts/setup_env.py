"""One-off secure .env generator; no actual secrets committed to Git."""

from pathlib import Path
from secrets import token_urlsafe

root = Path(__file__).resolve().parents[1]
target = root / ".env"
if target.exists():
    print(".env уже существует: ничего не перезаписываем")
else:
    target.write_text(
        f"POSTGRES_PASSWORD={token_urlsafe(27)}\nSECRET_KEY={token_urlsafe(48)}\n",
        encoding="utf-8",
    )
    print(".env создан. Ключи и пароль случайные, в Git не попадают.")
