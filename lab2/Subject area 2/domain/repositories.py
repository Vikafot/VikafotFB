from typing import Protocol
from uuid import UUID

from .scooter import Scooter
from .trip import Trip


class ScooterRepository(Protocol):
    def get(self, scooter_id: UUID) -> Scooter | None: ...
    def save(self, scooter: Scooter) -> None: ...


class TripRepository(Protocol):
    def get(self, trip_id: UUID) -> Trip | None: ...
    def save(self, trip: Trip) -> None: ...