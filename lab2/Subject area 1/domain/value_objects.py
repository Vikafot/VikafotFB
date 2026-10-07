import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from .exceptions import InvalidValueObject


@dataclass(frozen=True)
class ISBN:
    value: str

    def __post_init__(self):
        if not re.fullmatch(r"\d{13}", self.value):
            raise InvalidValueObject("ISBN должен содержать ровно 13 цифр")


@dataclass(frozen=True)
class Money:
    amount: Decimal
    currency: str = "RUB"

    def __post_init__(self):
        if self.amount < 0:
            raise InvalidValueObject("Сумма не может быть отрицательной")
        if not self.currency:
            raise InvalidValueObject("Валюта не может быть пустой")


@dataclass(frozen=True)
class LoanPeriod:
    issue_date: date
    due_date: date

    def __post_init__(self):
        if self.due_date < self.issue_date:
            raise InvalidValueObject("Срок возврата не может быть раньше даты выдачи")

    def is_overdue(self, return_date: date) -> bool:
        return return_date > self.due_date

    def overdue_days(self, return_date: date) -> int:
        if not self.is_overdue(return_date):
            return 0
        return (return_date - self.due_date).days


@dataclass(frozen=True)
class Fine:
    money: Money
    days_overdue: int

    def __post_init__(self):
        if self.money.amount < 0:
            raise InvalidValueObject("Штраф не может быть отрицательным")
        if self.days_overdue < 0:
            raise InvalidValueObject("Число дней просрочки не может быть отрицательным")

    @staticmethod
    def calculate(period: LoanPeriod, return_date: date, rate_per_day: Decimal) -> "Fine":
        days = period.overdue_days(return_date)
        return Fine(money=Money(amount=rate_per_day * days), days_overdue=days)