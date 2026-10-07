from datetime import datetime
from uuid import UUID, uuid4

from .exceptions import DomainInvariantViolation
from .parking_session import ParkingSession
from .repositories import ParkingSessionRepository, ParkingSpotRepository
from .value_objects import LicensePlate, ParkingPeriod, Tariff


class StartParkingService:
    """Начало парковки: затрагивает ParkingSpot и ParkingSession."""

    def __init__(
        self,
        spots: ParkingSpotRepository,
        sessions: ParkingSessionRepository,
    ):
        self.spots = spots
        self.sessions = sessions

    def start(
        self,
        spot_id: UUID,
        plate: LicensePlate,
        start_time: datetime,
        tariff: Tariff,
    ) -> ParkingSession:
        spot = self.spots.get(spot_id)
        if spot is None:
            raise DomainInvariantViolation("Парковочное место не найдено")

        spot.occupy()                 # инвариант №1/№6/№7 внутри агрегата
        self.spots.save(spot)

        session = ParkingSession(
            id=uuid4(),
            spot_id=spot.id,          # только id
            plate=plate,
            tariff=tariff,
            period=ParkingPeriod(start=start_time),
        )
        self.sessions.save(session)
        return session


class FinishParkingService:
    """Завершение парковки: затрагивает ParkingSession и ParkingSpot."""

    def __init__(
        self,
        spots: ParkingSpotRepository,
        sessions: ParkingSessionRepository,
    ):
        self.spots = spots
        self.sessions = sessions

    def finish(self, session_id: UUID, end_time: datetime) -> ParkingSession:
        session = self.sessions.get(session_id)
        if session is None:
            raise DomainInvariantViolation("Сессия не найдена")

        session.finish(end_time)      # инварианты №2, №3, №4, №5
        self.sessions.save(session)

        spot = self.spots.get(session.spot_id)
        if spot is None:
            raise DomainInvariantViolation("Парковочное место не найдено")
        spot.release()
        self.spots.save(spot)
        return session