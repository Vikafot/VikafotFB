from uuid import UUID

from domain.scooter import Scooter
from domain.trip import Trip


class InMemoryScooterRepository:
    def __init__(self):
        self._data: dict[UUID, Scooter] = {}

    def get(self, scooter_id: UUID) -> Scooter | None:
        return self._data.get(scooter_id)

    def save(self, scooter: Scooter) -> None:
        self._data[scooter.id] = scooter


class InMemoryTripRepository:
    def __init__(self):
        self._data: dict[UUID, Trip] = {}

    def get(self, trip_id: UUID) -> Trip | None:
        return self._data.get(trip_id)

    def save(self, trip: Trip) -> None:
        self._data[trip.id] = trip