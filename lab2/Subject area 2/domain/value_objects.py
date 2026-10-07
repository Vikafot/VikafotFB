from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from .exceptions import InvalidValueObject


@dataclass(frozen=True)
class ChargeLevel:
    percent: int

    def __post_init__(self):
        if not isinstance(self.percent, int):
            raise InvalidValueObject("Заряд должен быть целым числом")
        if not 0 <= self.percent <= 100:
            raise InvalidValueObject("Заряд должен быть в диапазоне 0..100")

    def is_below(self, threshold: int) -> bool:
        return self.percent < threshold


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
    price_per_minute: Decimal
    min_price: Decimal

    def __post_init__(self):
        if self.price_per_minute <= 0:
            raise InvalidValueObject("Цена за минуту должна быть положительной")
        if self.min_price < 0:
            raise InvalidValueObject("Минимальная стоимость не может быть отрицательной")

    def calculate(self, minutes: int) -> Money:
        if minutes < 0:
            raise InvalidValueObject("Длительность не может быть отрицательной")
        raw = self.price_per_minute * minutes
        return Money(amount=max(raw, self.min_price))


@dataclass(frozen=True)
class TripPeriod:
    start: datetime
    end: datetime | None = None

    def __post_init__(self):
        if self.end is not None and self.end < self.start:
            raise InvalidValueObject("Окончание не может быть раньше начала")

    def is_finished(self) -> bool:
        return self.end is not None

    def duration_minutes(self) -> int:
        if not self.is_finished():
            raise InvalidValueObject("Поездка ещё не завершена")
        delta = self.end - self.start
        return int(delta.total_seconds() // 60)