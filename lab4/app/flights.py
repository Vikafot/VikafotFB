"""Детерминированные данные и поиск маршрутов без сети и базы данных."""
import hashlib
import heapq
import random
from collections import defaultdict
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal

from pydantic import BaseModel, Field, model_validator

AIRPORTS = (
    "OVB", "SVO", "DME", "VKO", "LED", "SVX", "KZN", "AER", "KRR", "UFA",
    "KUF", "ROV", "VVO", "KHV", "IKT", "KJA", "OMS", "TOF", "BAX", "CEK",
    "PEE", "TJM", "YKS", "UUS", "PKC", "KGD", "MRV", "MCX", "GOJ", "ARH",
)


class Flight(BaseModel):
    carrier: str
    flight_number: str
    origin: str = Field(pattern=r"^[A-Z]{3}$")
    destination: str = Field(pattern=r"^[A-Z]{3}$")
    departure: datetime
    arrival: datetime
    price: Decimal = Field(gt=0)

    @model_validator(mode="after")
    def check_times(self):
        if self.departure.utcoffset() is None or self.arrival.utcoffset() is None:
            raise ValueError("Время должно содержать часовой пояс")
        if self.arrival <= self.departure or self.origin == self.destination:
            raise ValueError("Некорректный рейс")
        return self


def generate_flights(day: date, carrier: str, count: int) -> list[Flight]:
    # hash() зависит от процесса; SHA-256 даёт одинаковый seed при каждом запуске.
    seed = int.from_bytes(hashlib.sha256(f"{carrier}:{day}".encode()).digest(), "big")
    rng = random.Random(seed)
    midnight = datetime.combine(day, time(), timezone.utc)
    result = []
    for number in range(count):
        origin, destination = rng.sample(AIRPORTS, 2)
        departure = midnight + timedelta(minutes=rng.randrange(24 * 60))
        result.append(Flight(
            carrier=carrier, flight_number=f"{carrier}-{number + 1:04}",
            origin=origin, destination=destination, departure=departure,
            arrival=departure + timedelta(minutes=rng.randint(60, 360)),
            price=Decimal(rng.randint(1500, 30000)),
        ))
    return result


def build_routes(flights: list[Flight], origin: str, destination: str,
                 day: date, limit: int = 20) -> list[dict]:
    adjacency = defaultdict(list)
    for flight in flights:
        if flight.departure.astimezone(timezone.utc).date() == day:
            adjacency[flight.origin].append(flight)

    def walk(airport, path, visited, total):
        for flight in adjacency[airport]:
            if flight.destination in visited:
                continue
            if path:
                transfer = flight.departure - path[-1].arrival
                if not timedelta(hours=1) <= transfer <= timedelta(hours=6):
                    continue
            legs = path + [flight]
            price = total + flight.price
            if flight.destination == destination:
                yield {"flights": legs, "total_price": price}
            elif len(legs) < 3:
                yield from walk(flight.destination, legs,
                                visited | {flight.destination}, price)

    return heapq.nsmallest(limit, walk(origin, [], {origin}, Decimal(0)),
                          key=lambda route: (route["total_price"],
                                             tuple(f.flight_number for f in route["flights"])))
