from .exceptions import DomainInvariantViolation, EntityNotFound
from .value_objects import OfficeId, RoomId, WorkHours

class Office:
    """
    Агрегат Office. Корень агрегата.
    Хранит название, часы работы и список id комнат.
    Ссылается на Room только по идентификатору.
    """

    def __init__(self, office_id: OfficeId, name: str, work_hours: WorkHours):
        if not name.strip():
            raise DomainInvariantViolation("Название офиса не может быть пустым")
        self._id = office_id
        self._name = name
        self._work_hours = work_hours
        self._room_ids: list[RoomId] = []

    # только чтение
    @property
    def id(self) -> OfficeId:
        return self._id

    @property
    def name(self) -> str:
        return self._name

    @property
    def work_hours(self) -> WorkHours:
        return self._work_hours

    def room_ids(self) -> tuple[RoomId, ...]:
        return tuple(self._room_ids)

    # изменение состояния только через методы корня 
    def add_room(self, room_id: RoomId) -> None:
        if room_id in self._room_ids:
            raise DomainInvariantViolation(
                f"Комната {room_id.value} уже зарегистрирована в офисе"
            )
        self._room_ids.append(room_id)

    def remove_room(self, room_id: RoomId) -> None:
        if room_id not in self._room_ids:
            raise EntityNotFound(
                f"Комната {room_id.value} не найдена в офисе"
            )
        self._room_ids.remove(room_id)

    def change_work_hours(self, new_work_hours: WorkHours) -> None:
        self._work_hours = new_work_hours
