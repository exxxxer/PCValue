"""Repository integration test with SQLite; production PostgreSQL via Compose."""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from pcvalue.infrastructure.db import Base, SqlAlchemyAccountRepo, SqlAlchemyHistoryRepo
from pcvalue.services.accounts import AccountService
from pcvalue.services.history import HistoryService


def test_account_and_history_roundtrip() -> None:
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        accounts = SqlAlchemyAccountRepo(session)
        service = AccountService(accounts)
        user_id = service.register("User_01", "hashed-password-value")
        assert accounts.get_by_username("user_01") is not None
        assert accounts.get_by_username("user_01")[1] == "hashed-password-value"  # type: ignore[index]
        with pytest.raises(ValueError, match="занят"):
            service.register("user_01", "irrelevant")
        hist = HistoryService(SqlAlchemyHistoryRepo(session))
        hist.save(user_id, {"cpu": "Intel Core i5", "device_type": "desktop"}, 555.5)
        assert len(hist.list_for(user_id)) == 1
        assert hist.list_for(user_id)[0].prediction == 555.5
        assert hist.list_for(999) == []
    engine.dispose()
