from uuid import UUID

from domain.exceptions import EntityNotFound
from domain.ride import Ride
from domain.scooter import Scooter
from domain.user import User
from domain.value_objects import RideId, ScooterId, UserId

class InMemoryScooterRepository:
    def __init__(self):
        self._storage: dict[UUID, Scooter] = {}

    def get(self, scooter_id: ScooterId) -> Scooter:
        try:
            return self._storage[scooter_id.value]
        except KeyError:
            raise EntityNotFound(f"Scooter {scooter_id.value} не найден")

    def save(self, scooter: Scooter) -> None:
        self._storage[scooter.id.value] = scooter

class InMemoryUserRepository:
    def __init__(self):
        self._storage: dict[UUID, User] = {}

    def get(self, user_id: UserId) -> User:
        try:
            return self._storage[user_id.value]
        except KeyError:
            raise EntityNotFound(f"User {user_id.value} не найден")

    def save(self, user: User) -> None:
        self._storage[user.id.value] = user

class InMemoryRideRepository:
    def __init__(self):
        self._storage: dict[UUID, Ride] = {}

    def get(self, ride_id: RideId) -> Ride:
        try:
            return self._storage[ride_id.value]
        except KeyError:
            raise EntityNotFound(f"Ride {ride_id.value} не найден")

    def save(self, ride: Ride) -> None:
        self._storage[ride.id.value] = ride
