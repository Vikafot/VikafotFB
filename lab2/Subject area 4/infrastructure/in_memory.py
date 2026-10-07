from uuid import UUID

from domain.parking_session import ParkingSession
from domain.parking_spot import ParkingSpot


class InMemoryParkingSpotRepository:
    def __init__(self):
        self._data: dict[UUID, ParkingSpot] = {}

    def get(self, spot_id: UUID) -> ParkingSpot | None:
        return self._data.get(spot_id)

    def save(self, spot: ParkingSpot) -> None:
        self._data[spot.id] = spot


class InMemoryParkingSessionRepository:
    def __init__(self):
        self._data: dict[UUID, ParkingSession] = {}

    def get(self, session_id: UUID) -> ParkingSession | None:
        return self._data.get(session_id)

    def save(self, session: ParkingSession) -> None:
        self._data[session.id] = session