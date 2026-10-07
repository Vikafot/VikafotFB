from datetime import datetime, timedelta
from decimal import Decimal
from uuid import uuid4

from domain.exceptions import DomainInvariantViolation
from domain.services import StartTripService
from domain.scooter import Scooter, ScooterStatus
from domain.value_objects import ChargeLevel, Tariff
from infrastructure.in_memory import InMemoryScooterRepository, InMemoryTripRepository


def main():
    scooters = InMemoryScooterRepository()
    trips = InMemoryTripRepository()

    scooter = Scooter(id=uuid4(), charge=ChargeLevel(percent=80))
    scooters.save(scooter)

    service = StartTripService(scooters, trips)
    start = datetime(2026, 10, 4, 12, 0)
    tariff = Tariff(price_per_minute=Decimal("5"), min_price=Decimal("30"))

    trip = service.start(scooter.id, uuid4(), start, tariff)
    print("Поездка начата:", trip.id, "| Статус самоката:", scooter.status)

    end = start + timedelta(minutes=12)
    cost = trip.finish(end)
    trips.save(trip)
    print("Стоимость поездки:", cost.amount, cost.currency)

    scooter.mark_free()
    scooters.save(scooter)
    print("Самокат снова свободен:", scooter.status)

    # Демонстрация инварианта: разряженный самокат нельзя арендовать
    empty = Scooter(id=uuid4(), charge=ChargeLevel(percent=5))
    scooters.save(empty)
    try:
        service.start(empty.id, uuid4(), start, tariff)
    except DomainInvariantViolation as e:
        print("Ожидаемое нарушение:", e)


if __name__ == "__main__":
    main()