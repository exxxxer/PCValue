from pcvalue.domain.ports import AccountPort


class AccountService:
    def __init__(self, accounts: AccountPort) -> None:
        self.accounts = accounts

    def register(self, username: str, password_hash: str) -> int:
        normalized = username.strip().lower()
        if not 3 <= len(normalized) <= 40:
            raise ValueError("Логин должен содержать от 3 до 40 символов")
        if self.accounts.get_by_username(normalized):
            raise ValueError("Такой логин уже занят")
        return self.accounts.create(normalized, password_hash)
