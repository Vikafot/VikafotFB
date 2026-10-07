from datetime import datetime
from uuid import uuid4

from .exceptions import DomainInvariantViolation
from .repositories import RideRepository, ScooterRepository, UserRepository
from .ride import Ride
from .value_objects import RideId, ScooterId, UserId

class StartTripService:
    """
    Доменный сервис: операция «начать поездку».
    Затрагивает агрегаты Scooter и Ride, поэтому не может быть методом
    ни одного из них.
    """

    def __init__(
        self,
        scooters: ScooterRepository,
        users: UserRepository,
        rides: RideRepository,
    ):
        self._scooters = scooters
        self._users = users
        self._rides = rides

    def start(self, scooter_id: ScooterId, user_id: UserId) -> Ride:
        scooter = self._scooters.get(scooter_id)
        user = self._users.get(user_id)

        ride_id = RideId(uuid4())

        # 1. Перевести Scooter в RENTED (проверяет инварианты)
        scooter.start_rental(ride_id)

        # 2. Создать Ride
        ride = Ride(
            ride_id=ride_id,
            scooter_id=scooter.id,
            user_id=user.id,
            start_time=datetime.now(),
        )

        # 3. Сохранить оба агрегата
        self._scooters.save(scooter)
        self._rides.save(ride)

        return ride

class FinishTripService:
    """
    Доменный сервис: операция «завершить поездку».
    Затрагивает Ride (закрытие и расчёт) и Scooter (освобождение).
    """

    def __init__(
        self,
        scooters: ScooterRepository,
        rides: RideRepository,
    ):
        self._scooters = scooters
        self._rides = rides

    def finish(self, ride_id: RideId, end_time: datetime, tariff) -> Ride:
        ride = self._rides.get(ride_id)
        if ride.is_closed:
            raise DomainInvariantViolation("Эта поездка уже завершена")

        # 1. Закрыть Ride (внутри — проверка RidePeriod и расчёт стоимости)
        ride.close(end_time=end_time, tariff=tariff)

        # 2. Освободить Scooter
        scooter = self._scooters.get(ride.scooter_id)
        scooter.finish_rental()

        # 3. Сохранить оба агрегата
        self._rides.save(ride)
        self._scooters.save(scooter)

        return ride
