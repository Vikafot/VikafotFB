from datetime import datetime

from .exceptions import DomainInvariantViolation
from .value_objects import (
    CarNumber,
    Money,
    ParkingPeriod,
    ParkingTariff,
    SessionId,
    SpotId,
)

class ParkingSession:
    """
    Агрегат ParkingSession. Корень агрегата.
    Ссылается на ParkingSpot только по id.
    Инкапсулирует инварианты:
      - сессию нельзя закрыть дважды;
      - время выезда не раньше времени въезда (проверяется в ParkingPeriod);
      - стоимость рассчитывается по тарифу.
    """

    def __init__(
        self,
        session_id: SessionId,
        spot_id: SpotId,
        car_number: CarNumber,
        entry_time: datetime,
    ):
        self._id = session_id
        self._spot_id = spot_id
        self._car_number = car_number
        self._entry_time = entry_time
        self._exit_time: datetime | None = None
        self._cost: Money = Money.zero()

    # только чтение
    @property
    def id(self) -> SessionId:
        return self._id

    @property
    def spot_id(self) -> SpotId:
        return self._spot_id

    @property
    def car_number(self) -> CarNumber:
        return self._car_number

    @property
    def entry_time(self) -> datetime:
        return self._entry_time

    @property
    def exit_time(self) -> datetime | None:
        return self._exit_time

    @property
    def cost(self) -> Money:
        return self._cost

    @property
    def is_closed(self) -> bool:
        return self._exit_time is not None

    # изменение состояния только через методы корня
    def close(self, exit_time: datetime, tariff: ParkingTariff) -> None:
        """
        Инвариант 2: сессию нельзя закрыть дважды.
        Инвариант 3: время выезда не может быть раньше времени въезда
        (проверяется в ParkingPeriod).
        Инвариант 6: округление до полного часа вверх (в ParkingTariff).
        """
        if self.is_closed:
            raise DomainInvariantViolation("Сессия уже закрыта")

        period = ParkingPeriod(
            entry_time=self._entry_time,
            exit_time=exit_time,
        )
        self._exit_time = exit_time
        self._cost = tariff.calculate(period)
