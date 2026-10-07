from dataclasses import dataclass, field
from uuid import UUID

from .exceptions import DomainInvariantViolation
from .value_objects import ISBN


@dataclass
class Book:
    id: UUID
    isbn: ISBN
    title: str
    total_copies: int
    available_copies: int

    def __post_init__(self):
        if self.total_copies < 0:
            raise DomainInvariantViolation("Количество экземпляров не может быть отрицательным")
        if not 0 <= self.available_copies <= self.total_copies:
            raise DomainInvariantViolation(
                "Доступных экземпляров не может быть больше общего числа или меньше нуля"
            )

    def can_issue(self) -> bool:
        return self.available_copies > 0

    def issue_copy(self) -> None:
        """Уменьшает число доступных экземпляров. Инвариант №1."""
        if not self.can_issue():
            raise DomainInvariantViolation("Нет свободных экземпляров книги")
        self.available_copies -= 1

    def return_copy(self) -> None:
        if self.available_copies >= self.total_copies:
            raise DomainInvariantViolation("Нельзя вернуть больше экземпляров, чем было выдано")
        self.available_copies += 1