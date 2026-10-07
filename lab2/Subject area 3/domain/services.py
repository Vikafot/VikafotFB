from uuid import UUID

from .exceptions import DomainInvariantViolation
from .repositories import RoomRepository
from .room import Booking, Room
from .value_objects import BookingId, Participants, TimeSlot


class BookRoomService:
    """Создание брони. Формально затрагивает только Room,
    но оставляем сервис для единообразия сценариев бронирования."""

    def __init__(self, rooms: RoomRepository):
        self.rooms = rooms

    def book(
        self,
        room_id: UUID,
        booking_id: BookingId,
        employee_id: UUID,
        slot: TimeSlot,
        participants: Participants,
    ) -> Booking:
        room = self.rooms.get(room_id)
        if room is None:
            raise DomainInvariantViolation("Комната не найдена")
        booking = room.book(booking_id, employee_id, slot, participants)
        self.rooms.save(room)
        return booking


class MoveBookingService:
    """Перенос брони из одной комнаты в другую.

    Затрагивает ДВА агрегата Room: исходную и целевую.
    Поэтому это доменный сервис, а не метод агрегата.
    """

    def __init__(self, rooms: RoomRepository):
        self.rooms = rooms

    def move(
        self,
        from_room_id: UUID,
        to_room_id: UUID,
        booking_id: BookingId,
        new_slot: TimeSlot | None = None,
    ) -> Booking:
        if from_room_id == to_room_id:
            raise DomainInvariantViolation("Исходная и целевая комнаты совпадают")

        from_room = self.rooms.get(from_room_id)
        to_room = self.rooms.get(to_room_id)
        if from_room is None or to_room is None:
            raise DomainInvariantViolation("Одна из комнат не найдена")

        # Ищем бронь в исходной комнате
        booking = next(
            (b for b in from_room.bookings if b.id == booking_id), None
        )
        if booking is None:
            raise DomainInvariantViolation("Бронь не найдена в исходной комнате")

        slot = new_slot if new_slot is not None else booking.slot

        # Сначала пробуем создать в целевой — если не получится,
        # исходная комната останется нетронутой (инварианты целевой важнее)
        to_room.book(
            booking_id=booking.id,
            employee_id=booking.employee_id,
            slot=slot,
            participants=booking.participants,
        )
        from_room.cancel(booking_id)

        self.rooms.save(from_room)
        self.rooms.save(to_room)
        return next(b for b in to_room.bookings if b.id == booking_id)