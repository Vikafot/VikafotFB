from datetime import datetime, time
from uuid import uuid4

from domain.exceptions import DomainInvariantViolation
from domain.room import Room
from domain.services import BookRoomService, MoveBookingService
from domain.value_objects import (
    BookingId,
    Capacity,
    Participants,
    TimeSlot,
    WorkingHours,
)
from infrastructure.in_memory import InMemoryRoomRepository


def main():
    rooms = InMemoryRoomRepository()

    room_a = Room(
        id=uuid4(),
        name="Альфа",
        capacity=Capacity(value=10),
        working_hours=WorkingHours(open=time(9, 0), close=time(18, 0)),
    )
    room_b = Room(
        id=uuid4(),
        name="Бета",
        capacity=Capacity(value=6),
        working_hours=WorkingHours(open=time(9, 0), close=time(18, 0)),
    )
    rooms.save(room_a)
    rooms.save(room_b)

    book_service = BookRoomService(rooms)
    move_service = MoveBookingService(rooms)

    booking_id = BookingId(uuid4())
    slot = TimeSlot(
        start=datetime(2026, 10, 5, 10, 0),
        end=datetime(2026, 10, 5, 11, 0),
    )
    booking = book_service.book(
        room_a.id, booking_id, uuid4(), slot, Participants(count=4)
    )
    print("Создана бронь:", booking.id.value)

    # Нарушение инварианта: пересечение
    try:
        book_service.book(
            room_a.id,
            BookingId(uuid4()),
            uuid4(),
            TimeSlot(
                start=datetime(2026, 10, 5, 10, 30),
                end=datetime(2026, 10, 5, 11, 30),
            ),
            Participants(count=2),
        )
    except DomainInvariantViolation as e:
        print("Ожидаемое нарушение:", e)

    # Нарушение: превышение вместимости
    try:
        book_service.book(
            room_b.id,
            BookingId(uuid4()),
            uuid4(),
            TimeSlot(
                start=datetime(2026, 10, 5, 12, 0),
                end=datetime(2026, 10, 5, 13, 0),
            ),
            Participants(count=20),
        )
    except DomainInvariantViolation as e:
        print("Ожидаемое нарушение:", e)

    # Перенос брони через доменный сервис
    move_service.move(room_a.id, room_b.id, booking_id)
    print("После переноса: в A", len(room_a.bookings), "| в B", len(room_b.bookings))


if __name__ == "__main__":
    main()