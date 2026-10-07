import math
import re
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from .exceptions import InvalidValueObject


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
class Tariff:
    price_per_hour: Decimal

    def __post_init__(self):
        if self.price_per_hour <= 0:
            raise InvalidValueObject("Цена за час должна быть положительной")

    def calculate(self, minutes: int) -> Money:
        """Инвариант №5: округление вверх до полного часа, минимум 1 час."""
        if minutes < 0:
            raise InvalidValueObject("Длительность не может быть отрицательной")
        hours = max(1, math.ceil(minutes / 60))
        return Money(amount=self.price_per_hour * hours)


@dataclass(frozen=True)
class ParkingPeriod:
    start: datetime
    end: datetime | None = None

    def __post_init__(self):
        if self.end is not None and self.end < self.start:
            raise InvalidValueObject("Выезд не может быть раньше въезда")

    def is_finished(self) -> bool:
        return self.end is not None

    def duration_minutes(self) -> int:
        if not self.is_finished():
            raise InvalidValueObject("Сессия ещё не завершена")
        delta = self.end - self.start
        return int(delta.total_seconds() // 60)


@dataclass(frozen=True)
class LicensePlate:
    value: str

    def __post_init__(self):
        # Упрощённый формат: A123BC или A123BC77
        if not re.fullmatch(r"[A-Z]\d{3}[A-Z]{2}\d{0,3}", self.value):
            raise InvalidValueObject("Некорректный формат госномера")


@dataclass(frozen=True)
class SpotId:
    value: object  # UUID

    def __post_init__(self):
        from uuid import UUID
        if not isinstance(self.value, UUID):
            raise InvalidValueObject("SpotId должен быть UUID")