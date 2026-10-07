from datetime import datetime

from .exceptions import DomainInvariantViolation
from .value_objects import (
    Money,
    RideId,
    RidePeriod,
    ScooterId,
    Tariff,
    UserId,
)

class Ride:
    """
    Агрегат Ride. Корень агрегата.
    Ссылается на Scooter и User только по идентификаторам.
    Инкапсулирует инварианты:
      - нельзя закрыть поездку дважды;
      - стоимость рассчитывается при закрытии.
    """

    def __init__(
        self,
        ride_id: RideId,
        scooter_id: ScooterId,
        user_id: UserId,
        start_time: datetime,
    ):
        self._id = ride_id
        self._scooter_id = scooter_id
        self._user_id = user_id
        self._start_time = start_time
        self._end_time: datetime | None = None
        self._cost: Money = Money.zero()

    # только чтение 
    @property
    def id(self) -> RideId:
        return self._id

    @property
    def scooter_id(self) -> ScooterId:
        return self._scooter_id

    @property
    def user_id(self) -> UserId:
        return self._user_id

    @property
    def start_time(self) -> datetime:
        return self._start_time

    @property
    def end_time(self) -> datetime | None:
        return self._end_time

    @property
    def cost(self) -> Money:
        return self._cost

    @property
    def is_closed(self) -> bool:
        return self._end_time is not None

    # изменение состояния только через методы корня
    def close(self, end_time: datetime, tariff: Tariff) -> None:
        """
        Инвариант: нельзя закрыть дважды.
        Инвариант: время окончания не раньше времени начала
        (проверяется в RidePeriod).
        Стоимость рассчитывается по тарифу.
        """
        if self.is_closed:
            raise DomainInvariantViolation("Поездка уже завершена")

        period = RidePeriod(start_time=self._start_time, end_time=end_time)
        self._end_time = end_time
        self._cost = tariff.calculate(period)
