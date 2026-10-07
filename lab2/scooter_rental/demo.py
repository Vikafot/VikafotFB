from datetime import datetime, timedelta
from decimal import Decimal
from uuid import uuid4

from domain.exceptions import DomainInvariantViolation, InvalidValueObject
from domain.ride import Ride
from domain.scooter import Scooter
from domain.services import FinishTripService, StartTripService
from domain.user import User
from domain.value_objects import (
    BatteryLevel,
    ScooterId,
    Tariff,
    UserId,
)
from infrastructure.in_memory import (
    InMemoryRideRepository,
    InMemoryScooterRepository,
    InMemoryUserRepository,
)

def main():
    # инфраструктура
    scooters = InMemoryScooterRepository()
    users = InMemoryUserRepository()
    rides = InMemoryRideRepository()

    tariff = Tariff(price_per_minute=Decimal("5"), minimum_cost=Decimal("50"))
    start_service = StartTripService(scooters, users, rides)
    finish_service = FinishTripService(scooters, rides)

    # подготовка данных
    scooter = Scooter(
        scooter_id=ScooterId(uuid4()),
        battery=BatteryLevel(80),
    )
    scooters.save(scooter)

    user = User(
        user_id=UserId(uuid4()),
        full_name="Петров Пётр",
        payment_data="**** **** **** 1234",
    )
    users.save(user)

    print("Состояние самоката:", scooter.state.value)

    # начать поездку 
    ride = start_service.start(scooter.id, user.id)
    print("Состояние самоката после старта:", scooter.state.value)
    print("Текущая поездка:", scooter.current_ride_id.value)

    # попытка начать вторую поездку на том же самокате 
    try:
        start_service.start(scooter.id, user.id)
    except DomainInvariantViolation as e:
        print("Доменное исключение:", e)

    # завершить поездку с задержкой 
    end_time = ride.start_time + timedelta(minutes=30)
    finish_service.finish(ride.id, end_time=end_time, tariff=tariff)
    print("Состояние самоката после завершения:", scooter.state.value)
    print("Стоимость поездки:", ride.cost.amount, "₽")

    # попытка завершить ту же поездку дважды 
    try:
        finish_service.finish(ride.id, end_time=end_time, tariff=tariff)
    except DomainInvariantViolation as e:
        print("Доменное исключение:", e)

    # самокат с недостаточным зарядом 
    low_scooter = Scooter(
        scooter_id=ScooterId(uuid4()),
        battery=BatteryLevel(5),
    )
    scooters.save(low_scooter)
    try:
        start_service.start(low_scooter.id, user.id)
    except DomainInvariantViolation as e:
        print("Доменное исключение:", e)

    # некорректный объект-значение 
    try:
        BatteryLevel(150)
    except InvalidValueObject as e:
        print("Некорректный VO:", e)

if __name__ == "__main__":
    main()
