from enum import Enum

from .exceptions import DomainInvariantViolation
from .value_objects import SessionId, SpotId

class SpotState(Enum):
    FREE = "free"
    OCCUPIED = "occupied"

class ParkingSpot:
    """
    Агрегат ParkingSpot. Корень агрегата.
    Инкапсулирует инварианты:
      - место не может быть занято, пока предыдущая сессия не закрыта;
      - состояние места — только FREE или OCCUPIED.
    Ссылается на ParkingSession только по id.
    """

    def __init__(self, spot_id: SpotId, number: str):
        if not number.strip():
            raise DomainInvariantViolation("Номер места не может быть пустым")
        self._id = spot_id
        self._number = number
        self._state = SpotState.FREE
        self._current_session_id: SessionId | None = None

    # только чтение
    @property
    def id(self) -> SpotId:
        return self._id

    @property
    def number(self) -> str:
        return self._number

    @property
    def state(self) -> SpotState:
        return self._state

    @property
    def current_session_id(self) -> SessionId | None:
        return self._current_session_id

    # изменение состояния только через методы корня 
    def occupy(self, session_id: SessionId) -> None:
        """
        Инвариант 1: место не может быть занято, пока предыдущая сессия
        на нём не закрыта.
        """
        if self._state is SpotState.OCCUPIED:
            raise DomainInvariantViolation(
                "Нельзя занять место: оно уже занято"
            )
        self._state = SpotState.OCCUPIED
        self._current_session_id = session_id

    def free(self) -> None:
        if self._state is SpotState.FREE:
            raise DomainInvariantViolation(
                "Нельзя освободить место: оно уже свободно"
            )
        self._state = SpotState.FREE
        self._current_session_id = None
