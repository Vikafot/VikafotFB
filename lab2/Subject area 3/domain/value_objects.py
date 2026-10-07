from dataclasses import dataclass
from datetime import datetime, time
from uuid import UUID

from .exceptions import InvalidValueObject


@dataclass(frozen=True)
class Capacity:
    value: int

    def __post_init__(self):
        if self.value < 1:
            raise InvalidValueObject("Вместимость комнаты должна быть не менее 1")


@dataclass(frozen=True)
class Participants:
    count: int

    def __post_init__(self):
        if self.count < 1:
            raise InvalidValueObject("Число участников должно быть не менее 1")

    def fits_into(self, capacity: Capacity) -> bool:
        return self.count <= capacity.value


@dataclass(frozen=True)
class TimeSlot:
    start: datetime
    end: datetime

    def __post_init__(self):
        if self.end <= self.start:
            raise InvalidValueObject("Окончание должно быть позже начала")

    def overlaps(self, other: "TimeSlot") -> bool:
        return self.start < other.end and other.start < self.end

    def is_inside(self, wh: "WorkingHours") -> bool:
        return self.start.time() >= wh.open and self.end.time() <= wh.close


@dataclass(frozen=True)
class WorkingHours:
    open: time
    close: time

    def __post_init__(self):
        if self.close <= self.open:
            raise InvalidValueObject("Время закрытия должно быть позже открытия")


@dataclass(frozen=True)
class BookingId:
    value: UUID

    def __post_init__(self):
        if not isinstance(self.value, UUID):
            raise InvalidValueObject("BookingId должен быть UUID")