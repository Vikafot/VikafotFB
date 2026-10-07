from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from .exceptions import DomainInvariantViolation
from .value_objects import Money, Tariff, TripPeriod


@dataclass
class Trip:
    id: UUID
    scooter_id: UUID          # связь с Scooter — ТОЛЬКО по id
    user_id: UUID             # связь с User — ТОЛЬКО по id
    tariff: Tariff
    period: TripPeriod
    cost: Money | None = None

    def is_finished(self) -> bool:
        return self.cost is not None

    def finish(self, end_time: datetime) -> Money:
        """Инварианты №3, №4, №5."""
        if self.is_finished():
            raise DomainInvariantViolation("Поездка уже завершена")
        if end_time < self.period.start:
            raise DomainInvariantViolation("Время окончания раньше времени начала")

        self.period = TripPeriod(start=self.period.start, end=end_time)
        self.cost = self.tariff.calculate(self.period.duration_minutes())
        return self.cost