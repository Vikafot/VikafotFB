from uuid import UUID

from domain.exceptions import EntityNotFound
from domain.parking_session import ParkingSession
from domain.parking_spot import ParkingSpot
from domain.value_objects import SessionId, SpotId

class InMemoryParkingSpotRepository:
    def __init__(self):
        self._storage: dict[UUID, ParkingSpot] = {}

    def get(self, spot_id: SpotId) -> ParkingSpot:
        try:
            return self._storage[spot_id.value]
        except KeyError:
            raise EntityNotFound(f"ParkingSpot {spot_id.value} не найден")

    def save(self, spot: ParkingSpot) -> None:
        self._storage[spot.id.value] = spot

class InMemoryParkingSessionRepository:
    def __init__(self):
        self._storage: dict[UUID, ParkingSession] = {}

    def get(self, session_id: SessionId) -> ParkingSession:
        try:
            return self._storage[session_id.value]
        except KeyError:
            raise EntityNotFound(f"ParkingSession {session_id.value} не найдена")

    def save(self, session: ParkingSession) -> None:
        self._storage[session.id.value] = session
