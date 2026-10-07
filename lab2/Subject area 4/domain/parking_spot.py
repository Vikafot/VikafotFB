from dataclasses import dataclass
from enum import Enum
from uuid import UUID

from .exceptions import DomainInvariantViolation


class SpotStatus(Enum):
    FREE = "free"
    OCCUPIED = "occupied"


@dataclass
class ParkingSpot:
    id: UUID
    number: str
    status: SpotStatus = SpotStatus.FREE
    is_active: bool = True

    def is_available(self) -> bool:
        """Инварианты №1, №6, №7: место свободно И активно."""
        return self.is_active and self.status is SpotStatus.FREE

    def occupy(self) -> None:
        """Инвариант №1: нельзя занять уже занятое место."""
        if not self.is_active:
            raise DomainInvariantViolation("Место закрыто и недоступно для парковки")
        if self.status is SpotStatus.OCCUPIED:
            raise DomainInvariantViolation("Место уже занято")
        self.status = SpotStatus.OCCUPIED

    def release(self) -> None:
        if self.status is not SpotStatus.OCCUPIED:
            raise DomainInvariantViolation("Место и так свободно")
        self.status = SpotStatus.FREE

    def deactivate(self) -> None:
        if self.status is SpotStatus.OCCUPIED:
            raise DomainInvariantViolation("Нельзя закрыть занятое место")
        self.is_active = False

    def activate(self) -> None:
        self.is_active = True