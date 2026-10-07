from dataclasses import dataclass
from enum import Enum
from uuid import UUID

from .exceptions import DomainInvariantViolation
from .value_objects import ChargeLevel


class ScooterStatus(Enum):
    FREE = "free"
    RENTED = "rented"
    MAINTENANCE = "maintenance"


@dataclass
class Scooter:
    id: UUID
    charge: ChargeLevel
    status: ScooterStatus = ScooterStatus.FREE
    min_charge_threshold: int = 20

    def is_available(self) -> bool:
        """Инвариант №1 и №2: свободен И заряжен выше порога."""
        return (
            self.status is ScooterStatus.FREE
            and not self.charge.is_below(self.min_charge_threshold)
        )

    def mark_rented(self) -> None:
        """Инвариант №2: нельзя арендовать занятый/на обслуживании."""
        if not self.is_available():
            raise DomainInvariantViolation(
                "Самокат недоступен для аренды: занят, на обслуживании или разряжен"
            )
        self.status = ScooterStatus.RENTED

    def mark_free(self) -> None:
        if self.status is not ScooterStatus.RENTED:
            raise DomainInvariantViolation("Самокат не был арендован")
        self.status = ScooterStatus.FREE

    def send_to_maintenance(self) -> None:
        if self.status is ScooterStatus.RENTED:
            raise DomainInvariantViolation(
                "Нельзя отправить на обслуживание арендованный самокат"
            )
        self.status = ScooterStatus.MAINTENANCE

    def update_charge(self, new_level: ChargeLevel) -> None:
        if self.status is ScooterStatus.RENTED:
            raise DomainInvariantViolation(
                "Нельзя менять заряд самоката, пока он в аренде"
            )
        self.charge = new_level