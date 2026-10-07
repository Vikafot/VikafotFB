from .exceptions import DomainInvariantViolation
from .value_objects import UserId

class User:
    """Агрегат User. Корень агрегата."""

    def __init__(self, user_id: UserId, full_name: str, payment_data: str):
        if not full_name.strip():
            raise DomainInvariantViolation("Имя пользователя не может быть пустым")
        if not payment_data.strip():
            raise DomainInvariantViolation("Платёжные данные не могут быть пустыми")
        self._id = user_id
        self._full_name = full_name
        self._payment_data = payment_data

    @property
    def id(self) -> UserId:
        return self._id

    @property
    def full_name(self) -> str:
        return self._full_name

    @property
    def payment_data(self) -> str:
        return self._payment_data

    def update_payment_data(self, new_data: str) -> None:
        if not new_data.strip():
            raise DomainInvariantViolation(
                "Платёжные данные не могут быть пустыми"
            )
        self._payment_data = new_data
