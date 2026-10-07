from dataclasses import dataclass
from uuid import uuid4

from .exceptions import DomainInvariantViolation, EntityNotFound
from .value_objects import (
    BookingId,
    BookingPeriod,
    EmployeeId,
    OfficeId,
    ParticipantCount,
    RoomId,
)

@dataclass
class Booking:
    """
    Внутренняя сущность агрегата Room. Снаружи недоступна напрямую.
    Изменять её можно только через методы Room.
    """

    id: BookingId
    period: BookingPeriod
    employee_id: EmployeeId
    participants: ParticipantCount

class Room:
    """
    Агрегат Room. Корень агрегата.
    Инкапсулирует инварианты:
      - число участников не превышает вместимость;
      - брони на одну комнату не пересекаются по времени.
    Хранит office_id, а не объект Office (связь по идентификатору).
    """

    def __init__(self, room_id: RoomId, office_id: OfficeId, capacity: int):
        if capacity <= 0:
            raise DomainInvariantViolation(
                "Вместимость комнаты должна быть положительной"
            )
        self._id = room_id
        self._office_id = office_id
        self._capacity = capacity
        self._bookings: list[Booking] = []

    # только чтение 
    @property
    def id(self) -> RoomId:
        return self._id

    @property
    def office_id(self) -> OfficeId:
        return self._office_id

    @property
    def capacity(self) -> int:
        return self._capacity

    def bookings(self) -> tuple[Booking, ...]:
        return tuple(self._bookings)

    # изменение состояния только через методы корня 
    def add_booking(
        self,
        period: BookingPeriod,
        employee_id: EmployeeId,
        participants: ParticipantCount,
    ) -> BookingId:
        """
        Инвариант 1: число участников не превышает вместимость комнаты.
        Инвариант 2: брони на одну комнату не пересекаются по времени.
        """
        if participants.value > self._capacity:
            raise DomainInvariantViolation(
                f"Число участников ({participants.value}) превышает "
                f"вместимость комнаты ({self._capacity})"
            )

        for existing in self._bookings:
            if existing.period.overlaps(period):
                raise DomainInvariantViolation(
                    "Бронь пересекается по времени с существующей бронью "
                    "на эту комнату"
                )

        booking_id = BookingId(uuid4())
        self._bookings.append(
            Booking(
                id=booking_id,
                period=period,
                employee_id=employee_id,
                participants=participants,
            )
        )
        return booking_id

    def cancel_booking(self, booking_id: BookingId) -> None:
        for i, b in enumerate(self._bookings):
            if b.id == booking_id:
                self._bookings.pop(i)
                return
        raise EntityNotFound(
            f"Бронь {booking_id.value} не найдена в комнате"
        )

    def _get_booking(self, booking_id: BookingId) -> Booking:
        for b in self._bookings:
            if b.id == booking_id:
                return b
        raise EntityNotFound(
            f"Бронь {booking_id.value} не найдена в комнате"
        )

    def reschedule_booking(
        self, booking_id: BookingId, new_period: BookingPeriod
    ) -> None:
        """Перенести бронь на новое время с проверкой непересечения."""
        booking = self._get_booking(booking_id)

        for existing in self._bookings:
            if existing.id == booking_id:
                continue
            if existing.period.overlaps(new_period):
                raise DomainInvariantViolation(
                    "Новое время пересекается с другой бронью этой комнаты"
                )

        booking.period = new_period
