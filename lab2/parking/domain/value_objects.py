from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, ROUND_CEILING
from uuid import UUID

from .exceptions import InvalidValueObject

@dataclass(frozen=True)
class SpotId:
    value: UUID

    def __post_init__(self):
        if not isinstance(self.value, UUID):
            raise InvalidValueObject("SpotId должен быть UUID")

@dataclass(frozen=True)
class SessionId:
    value: UUID

    def __post_init__(self):
        if not isinstance(self.value, UUID):
            raise InvalidValueObject("SessionId должен быть UUID")

@dataclass(frozen=True)
class CarNumber:
    value: str

    def __post_init__(self):
        normalized = self.value.strip().upper()
        if not normalized:
            raise InvalidValueObject("Номер автомобиля не может быть пустым")
        if len(normalized) < 4:
            raise InvalidValueObject(
                f"Номер автомобиля слишком короткий: {self.value!r}"
            )

@dataclass(frozen=True)
class Money:
    amount: Decimal

    def __post_init__(self):
        if self.amount < 0:
            raise InvalidValueObject("Стоимость не может быть отрицательной")

    @classmethod
    def zero(cls) -> "Money":
        return cls(amount=Decimal("0"))

@dataclass(frozen=True)
class ParkingPeriod:
    """Интервал парковки: въезд и выезд."""

    entry_time: datetime
    exit_time: datetime

    def __post_init__(self):
        if self.exit_time < self.entry_time:
            raise InvalidValueObject(
                "Время выезда не может быть раньше времени въезда"
            )

    def duration_hours_ceiled(self) -> int:
        """Длительность в часах, округлённая вверх до полного часа."""
        seconds = (self.exit_time - self.entry_time).total_seconds()
        if seconds == 0:
            return 0
        hours = Decimal(seconds) / Decimal(3600)
        return int(hours.to_integral_value(rounding=ROUND_CEILING))

@dataclass(frozen=True)
class ParkingTariff:
    """Тариф: цена за час. Округление до полного часа вверх."""

    price_per_hour: Decimal

    def __post_init__(self):
        if self.price_per_hour <= 0:
            raise InvalidValueObject("Цена за час должна быть больше нуля")

    def calculate(self, period: ParkingPeriod) -> Money:
        hours = period.duration_hours_ceiled()
        return Money(amount=self.price_per_hour * hours)
