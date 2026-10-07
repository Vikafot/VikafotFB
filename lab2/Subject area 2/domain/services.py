from datetime import datetime
from uuid import UUID, uuid4

from .exceptions import DomainInvariantViolation
from .repositories import ScooterRepository, TripRepository
from .trip import Trip
from .value_objects import Tariff, TripPeriod


class StartTripService:
    """Начало поездки: затрагивает Scooter и Trip."""

    def __init__(self, scooters: ScooterRepository, trips: TripRepository):
        self.scooters = scooters
        self.trips = trips

    def start(
        self,
        scooter_id: UUID,
        user_id: UUID,
        start_time: datetime,
        tariff: Tariff,
    ) -> Trip:
        scooter = self.scooters.get(scooter_id)
        if scooter is None:
            raise DomainInvariantViolation("Самокат не найден")

        scooter.mark_rented()        # проверка инвариантов внутри агрегата
        self.scooters.save(scooter)

        trip = Trip(
            id=uuid4(),
            scooter_id=scooter.id,   # только id
            user_id=user_id,         # только id
            tariff=tariff,
            period=TripPeriod(start=start_time),
        )
        self.trips.save(trip)
        return trip