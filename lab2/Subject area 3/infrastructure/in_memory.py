from uuid import UUID

from domain.room import Room


class InMemoryRoomRepository:
    def __init__(self):
        self._data: dict[UUID, Room] = {}

    def get(self, room_id: UUID) -> Room | None:
        return self._data.get(room_id)

    def save(self, room: Room) -> None:
        self._data[room.id] = room