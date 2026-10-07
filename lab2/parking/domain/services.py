from datetime import datetime
from uuid import uuid4

from .exceptions import DomainInvariantViolation
from .parking_session import ParkingSession
from .repositories import ParkingSessionRepository, ParkingSpotRepository
from .value_objects import (
    CarNumber,
    ParkingTariff,
    SessionId,
    SpotId,
)

class EnterParkingService:
    """
    Доменный сервис: операция «въезд на парковку».
    Затрагивает агрегаты ParkingSpot (занятие места) и ParkingSession
    (создание сессии), поэтому не может быть методом ни одного из них.
    """

    def __init__(
        self,
        spots: ParkingSpotRepository,
        sessions: ParkingSessionRepository,
    ):
        self._spots = spots
        self._sessions = sessions

    def enter(
        self,
        spot_id: SpotId,
        car_number: CarNumber,
        entry_time: datetime,
    ) -> ParkingSession:
        spot = self._spots.get(spot_id)

        session_id = SessionId(uuid4())

        # 1. Занять место (проверит, что оно свободно)
        spot.occupy(session_id)

        # 2. Создать сессию
        session = ParkingSession(
            session_id=session_id,
            spot_id=spot.id,
            car_number=car_number,
            entry_time=entry_time,
        )

        # 3. Сохранить оба агрегата
        self._spots.save(spot)
        self._sessions.save(session)

        return session

class ExitParkingService:
    """
    Доменный сервис: операция «выезд с парковки».
    Затрагивает агрегаты ParkingSession (закрытие, расчёт) и ParkingSpot
    (освобождение места).
    """

    def __init__(
        self,
        spots: ParkingSpotRepository,
        sessions: ParkingSessionRepository,
    ):
        self._spots = spots
        self._sessions = sessions

    def exit(
        self,
        session_id: SessionId,
        exit_time: datetime,
        tariff: ParkingTariff,
    ) -> ParkingSession:
        session = self._sessions.get(session_id)
        if session.is_closed:
            raise DomainInvariantViolation("Эта сессия уже закрыта")

        # 1. Закрыть сессию (проверит ParkingPeriod, посчитает стоимость)
        session.close(exit_time=exit_time, tariff=tariff)

        # 2. Освободить место
        spot = self._spots.get(session.spot_id)
        spot.free()

        # 3. Сохранить оба агрегата
        self._sessions.save(session)
        self._spots.save(spot)

        return session
