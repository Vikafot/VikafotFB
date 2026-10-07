from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from .exceptions import DomainInvariantViolation
from .value_objects import LicensePlate, Money, ParkingPeriod, Tariff


@dataclass
class ParkingSession:
    id: UUID
    spot_id: UUID                    # связь с ParkingSpot — ТОЛЬКО по id
    plate: LicensePlate
    tariff: Tariff
    period: ParkingPeriod
    cost: Money | None = None

    def is_finished(self) -> bool:
        return self.cost is not None

    def finish(self, end_time: datetime) -> Money:
        """Инварианты №2, №3, №4, №5."""
        if self.is_finished():
            raise DomainInvariantViolation("Сессия уже закрыта")
        if end_time < self.period.start:
            raise DomainInvariantViolation("Время выезда раньше времени въезда")

        self.period = ParkingPeriod(start=self.period.start, end=end_time)
        self.cost = self.tariff.calculate(self.period.duration_minutes())
        return self.cost