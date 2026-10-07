from datetime import datetime, timedelta
from decimal import Decimal
from uuid import uuid4

from domain.exceptions import DomainInvariantViolation
from domain.parking_spot import ParkingSpot
from domain.services import FinishParkingService, StartParkingService
from domain.value_objects import LicensePlate, Tariff
from infrastructure.in_memory import (
    InMemoryParkingSessionRepository,
    InMemoryParkingSpotRepository,
)


def main():
    spots = InMemoryParkingSpotRepository()
    sessions = InMemoryParkingSessionRepository()

    spot = ParkingSpot(id=uuid4(), number="A-01")
    spots.save(spot)

    start_service = StartParkingService(spots, sessions)
    finish_service = FinishParkingService(spots, sessions)

    start = datetime(2026, 10, 7, 10, 0)
    tariff = Tariff(price_per_hour=Decimal("100"))

    session = start_service.start(spot.id, LicensePlate("A123BC"), start, tariff)
    print("Сессия начата:", session.id, "| Статус места:", spot.status)

    # Попытка занять то же место, ожидаем нарушение
    try:
        start_service.start(spot.id, LicensePlate("B456DE"), start, tariff)
    except DomainInvariantViolation as e:
        print("Ожидаемое нарушение:", e)

    # завершение через 1:20 час округление вверх 
    end = start + timedelta(hours=1, minutes=20)
    finish_service.finish(session.id, end)
    print("Стоимость:", session.cost.amount, session.cost.currency)
    print("Статус места после выезда:", spot.status)

    # Попытка закрыть сессию дважды, ожидаем нарушение
    try:
        finish_service.finish(session.id, end + timedelta(minutes=5))
    except DomainInvariantViolation as e:
        print("Ожидаемое нарушение:", e)


if __name__ == "__main__":
    main()