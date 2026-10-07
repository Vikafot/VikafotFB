from dataclasses import dataclass, field
from uuid import UUID

from .exceptions import DomainInvariantViolation
from .value_objects import (
    BookingId,
    Capacity,
    Participants,
    TimeSlot,
    WorkingHours,
)


@dataclass
class Booking:
    """Вложенная сущность агрегата Room. Снаружи недоступна напрямую."""

    id: BookingId
    employee_id: UUID           # связь с сотрудником — ТОЛЬКО по id
    slot: TimeSlot
    participants: Participants


@dataclass
class Room:
    id: UUID
    name: str
    capacity: Capacity
    working_hours: WorkingHours
    _bookings: list[Booking] = field(default_factory=list, repr=False)

    # --- Чтение состояния ---

    @property
    def bookings(self) -> tuple[Booking, ...]:
        """Только для чтения: отдаём неизменяемый снимок."""
        return tuple(self._bookings)

    def _find(self, booking_id: BookingId) -> Booking | None:
        for b in self._bookings:
            if b.id == booking_id:
                return b
        return None

    # --- Инварианты ---

    def _check_no_overlap(self, slot: TimeSlot) -> None:
        """Инвариант №4: брони не пересекаются."""
        for b in self._bookings:
            if b.slot.overlaps(slot):
                raise DomainInvariantViolation(
                    "Бронь пересекается с существующей бронью на эту комнату"
                )

    def _check_within_working_hours(self, slot: TimeSlot) -> None:
        """Инварианты №2, №3: бронь внутри часов работы офиса."""
        if not slot.is_inside(self.working_hours):
            raise DomainInvariantViolation(
                "Бронь выходит за пределы часов работы офиса"
            )

    # --- Операции (изменение состояния только через них) ---

    def book(
        self,
        booking_id: BookingId,
        employee_id: UUID,
        slot: TimeSlot,
        participants: Participants,
    ) -> Booking:
        """Создаёт бронь. Инварианты №1, №2, №3, №4."""
        if not participants.fits_into(self.capacity):
            raise DomainInvariantViolation(
                "Число участников превышает вместимость комнаты"
            )
        self._check_within_working_hours(slot)
        self._check_no_overlap(slot)

        booking = Booking(
            id=booking_id,
            employee_id=employee_id,
            slot=slot,
            participants=participants,
        )
        self._bookings.append(booking)
        return booking

    def cancel(self, booking_id: BookingId) -> None:
        """Отмена брони — тоже только через корень агрегата."""
        booking = self._find(booking_id)
        if booking is None:
            raise DomainInvariantViolation("Бронь не найдена")
        self._bookings.remove(booking)