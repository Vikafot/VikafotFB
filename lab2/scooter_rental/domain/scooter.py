from enum import Enum

from .exceptions import DomainInvariantViolation
from .value_objects import BatteryLevel, RideId, ScooterId

class ScooterState(Enum):
    FREE = "free"
    RENTED = "rented"
    MAINTENANCE = "maintenance"

MIN_BATTERY_THRESHOLD = 15

class Scooter:
    """
    Агрегат Scooter. Корень агрегата.
    Инкапсулирует инварианты:
      - нельзя начать аренду при заряде ниже порога;
      - нельзя начать аренду дважды;
      - нельзя начать аренду из состояния maintenance.
    """

    def __init__(self, scooter_id: ScooterId, battery: BatteryLevel):
        self._id = scooter_id
        self._battery = battery
        self._state = ScooterState.FREE
        self._current_ride_id: RideId | None = None

    # только чтение 
    @property
    def id(self) -> ScooterId:
        return self._id

    @property
    def battery(self) -> BatteryLevel:
        return self._battery

    @property
    def state(self) -> ScooterState:
        return self._state

    @property
    def current_ride_id(self) -> RideId | None:
        return self._current_ride_id

    # изменение состояния только через методы корня 
    def start_rental(self, ride_id: RideId) -> None:
        if self._state is ScooterState.MAINTENANCE:
            raise DomainInvariantViolation(
                "Нельзя начать аренду: самокат на обслуживании"
            )
        if self._state is ScooterState.RENTED:
            raise DomainInvariantViolation(
                "Нельзя начать аренду: самокат уже арендован"
            )
        if self._battery.is_below(MIN_BATTERY_THRESHOLD):
            raise DomainInvariantViolation(
                f"Нельзя начать аренду: заряд {self._battery.percent}% "
                f"ниже порога {MIN_BATTERY_THRESHOLD}%"
            )
        self._state = ScooterState.RENTED
        self._current_ride_id = ride_id

    def finish_rental(self) -> None:
        if self._state is not ScooterState.RENTED:
            raise DomainInvariantViolation(
                "Нельзя завершить аренду: самокат не арендован"
            )
        self._state = ScooterState.FREE
        self._current_ride_id = None

    def send_to_maintenance(self) -> None:
        if self._state is ScooterState.RENTED:
            raise DomainInvariantViolation(
                "Нельзя отправить на обслуживание арендованный самокат"
            )
        self._state = ScooterState.MAINTENANCE

    def complete_maintenance(self) -> None:
        if self._state is not ScooterState.MAINTENANCE:
            raise DomainInvariantViolation(
                "Нельзя завершить обслуживание: самокат не на обслуживании"
            )
        self._state = ScooterState.FREE

    def charge(self, new_battery: BatteryLevel) -> None:
        if self._state is ScooterState.RENTED:
            raise DomainInvariantViolation(
                "Нельзя заряжать арендованный самокат"
            )
        self._battery = new_battery
