from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from .exceptions import InvalidValueObject


@dataclass(frozen=True)
class ScooterId:
    value: UUID

    def __post_init__(self):
        if not isinstance(self.value, UUID):
            raise InvalidValueObject("ScooterId должен быть UUID")


@dataclass(frozen=True)
class RideId:
    value: UUID

    def __post_init__(self):
        if not isinstance(self.value, UUID):
            raise InvalidValueObject("RideId должен быть UUID")


@dataclass(frozen=True)
class UserId:
    value: UUID

    def __post_init__(self):
        if not isinstance(self.value, UUID):
            raise InvalidValueObject("UserId должен быть UUID")


@dataclass(frozen=True)
class BatteryLevel:
    """Уровень заряда в процентах, от 0 до 100."""

    percent: int

    def __post_init__(self):
        if not isinstance(self.percent, int):
            raise InvalidValueObject("Уровень заряда должен быть целым числом")
        if not (0 <= self.percent <= 100):
            raise InvalidValueObject(
                f"Уровень заряда должен быть в диапазоне 0..100, получено: {self.percent}"
            )

    def is_below(self, threshold: int) -> bool:
        return self.percent < threshold


@dataclass(frozen=True)
class Money:
    amount: Decimal

    def __post_init__(self):
        if self.amount < 0:
            raise InvalidValueObject("Сумма не может быть отрицательной")

    @classmethod
    def zero(cls) -> "Money":
        return cls(amount=Decimal("0"))


@dataclass(frozen=True)
class RidePeriod:
    start_time: datetime
    end_time: datetime

    def __post_init__(self):
        if self.end_time < self.start_time:
            raise InvalidValueObject(
                "Время окончания поездки не может быть раньше времени начала"
            )

    def duration_minutes(self) -> int:
        delta = self.end_time - self.start_time
        return int(delta.total_seconds() // 60)


@dataclass(frozen=True)
class Tariff:
    """Тариф: цена за минуту и минимальная стоимость поездки."""

    price_per_minute: Decimal
    minimum_cost: Decimal

    def __post_init__(self):
        if self.price_per_minute <= 0:
            raise InvalidValueObject("Цена за минуту должна быть больше нуля")
        if self.minimum_cost < 0:
            raise InvalidValueObject("Минимальная стоимость не может быть отрицательной")

    def calculate(self, period: RidePeriod) -> Money:
        minutes = period.duration_minutes()
        raw = self.price_per_minute * minutes
        if raw < self.minimum_cost:
            raw = self.minimum_cost
        return Money(amount=raw)
