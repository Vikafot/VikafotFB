from datetime import datetime, time
from uuid import uuid4

from domain.employee import Employee
from domain.exceptions import DomainInvariantViolation, InvalidValueObject
from domain.office import Office
from domain.room import Room
from domain.services import BookRoomService
from domain.value_objects import (
    BookingPeriod,
    EmployeeId,
    OfficeId,
    ParticipantCount,
    RoomId,
    WorkHours,
)
from infrastructure.in_memory import (
    InMemoryEmployeeRepository,
    InMemoryOfficeRepository,
    InMemoryRoomRepository,
)


def main():
    # инфраструктура 
    offices = InMemoryOfficeRepository()
    rooms = InMemoryRoomRepository()
    employees = InMemoryEmployeeRepository()

    book_service = BookRoomService(offices, rooms, employees)

    # подготовка данных 
    office = Office(
        office_id=OfficeId(uuid4()),
        name="Головной офис",
        work_hours=WorkHours(open_time=time(9, 0), close_time=time(18, 0)),
    )
    offices.save(office)

    room = Room(
        room_id=RoomId(uuid4()),
        office_id=office.id,
        capacity=5,
    )
    office.add_room(room.id)
    offices.save(office)
    rooms.save(room)

    employee = Employee(
        employee_id=EmployeeId(uuid4()),
        full_name="Сидоров Сидор",
        department="Разработка",
    )
    employees.save(employee)

    print("Комнат в офисе:", len(office.room_ids()))
    print("Броней в комнате:", len(room.bookings()))

    # успешная бронь: 10:00–11:00, 3 участника 
    period1 = BookingPeriod(
        start=datetime(2026, 9, 10, 10, 0),
        end=datetime(2026, 9, 10, 11, 0),
    )
    booking1 = book_service.book(
        room_id=room.id,
        employee_id=employee.id,
        period=period1,
        participants=ParticipantCount(3),
    )
    print("Бронь 1 создана:", booking1.value)
    print("Броней в комнате:", len(room.bookings()))

    # попытка пересекающейся брони: 10:30–11:30 
    period2 = BookingPeriod(
        start=datetime(2026, 9, 10, 10, 30),
        end=datetime(2026, 9, 10, 11, 30),
    )
    try:
        book_service.book(
            room_id=room.id,
            employee_id=employee.id,
            period=period2,
            participants=ParticipantCount(2),
        )
    except DomainInvariantViolation as e:
        print("Доменное исключение:", e)

    # попытка брони с числом участников больше вместимости 
    period3 = BookingPeriod(
        start=datetime(2026, 9, 10, 12, 0),
        end=datetime(2026, 9, 10, 13, 0),
    )
    try:
        book_service.book(
            room_id=room.id,
            employee_id=employee.id,
            period=period3,
            participants=ParticipantCount(10),
        )
    except DomainInvariantViolation as e:
        print("Доменное исключение:", e)

    # попытка брони вне часов работы офиса: 19:00–20:00 
    period4 = BookingPeriod(
        start=datetime(2026, 9, 10, 19, 0),
        end=datetime(2026, 9, 10, 20, 0),
    )
    try:
        book_service.book(
            room_id=room.id,
            employee_id=employee.id,
            period=period4,
            participants=ParticipantCount(2),
        )
    except DomainInvariantViolation as e:
        print("Доменное исключение:", e)

    # отмена брони 
    room.cancel_booking(booking1)
    print("Броней в комнате после отмены:", len(room.bookings()))

    # некорректный объект-значение: 0 участников 
    try:
        ParticipantCount(0)
    except InvalidValueObject as e:
        print("Некорректный VO:", e)

    # некорректный BookingPeriod: конец раньше начала 
    try:
        BookingPeriod(
            start=datetime(2026, 9, 10, 12, 0),
            end=datetime(2026, 9, 10, 11, 0),
        )
    except InvalidValueObject as e:
        print("Некорректный VO:", e)


if __name__ == "__main__":
    main()
