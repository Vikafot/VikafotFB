from typing import Protocol
from uuid import UUID

from .room import Room


class RoomRepository(Protocol):
    def get(self, room_id: UUID) -> Room | None: ...
    def save(self, room: Room) -> None: ...