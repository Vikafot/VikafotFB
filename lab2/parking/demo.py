from datetime import datetime, timedelta
from decimal import Decimal
from uuid import uuid4

from domain.exceptions import DomainInvariantViolation, InvalidValueObject
from domain.parking_spot import ParkingSpot
from domain.services import EnterParkingService, ExitParkingService
from domain.value_objects import (
    CarNumber,
    ParkingTariff,
    SpotId,
)
from infrastructure.in_memory import (
    InMemoryParkingSessionRepository,
    InMemoryParkingSpotRepository,
)

def main():
    # инфраструктура 
    spots = InMemoryParkingSpotRepository()
    sessions = InMemoryParkingSessionRepository()

    tariff = ParkingTariff(price_per_hour=Decimal("100"))
    enter_service = EnterParkingService(spots, sessions)
    exit_service = ExitParkingService(spots, sessions)

    # подготовка данных 
    spot = ParkingSpot(spot_id=SpotId(uuid4()), number="A-15")
    spots.save(spot)

    print("Состояние места:", spot.state.value)
    print("Текущая сессия:", spot.current_session_id)

    # въезд 
    entry_time = datetime(2026, 10, 5, 10, 0)
    session = enter_service.enter(
        spot_id=spot.id,
        car_number=CarNumber("A123BC"),
        entry_time=entry_time,
    )
    print("Состояние места после въезда:", spot.state.value)
    print("Текущая сессия:", spot.current_session_id.value)

    # попытка занять то же место повторно 
    try:
        enter_service.enter(
            spot_id=spot.id,
            car_number=CarNumber("X999YY"),
            entry_time=datetime(2026, 10, 5, 10, 30),
        )
    except DomainInvariantViolation as e:
        print("Доменное исключение:", e)

    # выезд через 2 часа 15 минут → округление до 3 часов 
    exit_time = entry_time + timedelta(hours=2, minutes=15)
    exit_service.exit(
        session_id=session.id,
        exit_time=exit_time,
        tariff=tariff,
    )
    print("Состояние места после выезда:", spot.state.value)
    print("Стоимость парковки:", session.cost.amount, "₽")

    # попытка закрыть ту же сессию дважды 
    try:
        exit_service.exit(
            session_id=session.id,
            exit_time=exit_time + timedelta(minutes=5),
            tariff=tariff,
        )
    except DomainInvariantViolation as e:
        print("Доменное исключение:", e)

    # некорректное время выезда 
    try:
        spot2 = ParkingSpot(spot_id=SpotId(uuid4()), number="B-20")
        spots.save(spot2)
        session2 = enter_service.enter(
            spot_id=spot2.id,
            car_number=CarNumber("M456OP"),
            entry_time=datetime(2026, 10, 5, 12, 0),
        )
        exit_service.exit(
            session_id=session2.id,
            exit_time=datetime(2026, 10, 5, 11, 0),
            tariff=tariff,
        )
    except InvalidValueObject as e:
        print("Некорректный VO:", e)

    # некорректный номер автомобиля 
    try:
        CarNumber("")
    except InvalidValueObject as e:
        print("Некорректный VO:", e)

if __name__ == "__main__":
    main()
