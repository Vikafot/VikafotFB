import os
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import (Column, DateTime, Index, Integer, MetaData, Numeric,
                        String, Table, UniqueConstraint, create_engine, select)

metadata = MetaData()
flights = Table(
    "flights", metadata,
    Column("id", Integer, primary_key=True),
    Column("carrier", String(32), nullable=False),
    Column("flight_number", String(40), nullable=False),
    Column("origin", String(3), nullable=False),
    Column("destination", String(3), nullable=False),
    Column("departure", DateTime(timezone=True), nullable=False),
    Column("arrival", DateTime(timezone=True), nullable=False),
    Column("price", Numeric(12, 2), nullable=False),
    UniqueConstraint("carrier", "flight_number", "departure", name="uq_flight"),
)
Index("ix_flights_departure", flights.c.departure)


def make_engine():
    return create_engine(os.getenv(
        "DATABASE_URL", "postgresql+psycopg://app:app@localhost:5432/flights"
    ), pool_size=10, max_overflow=0, pool_pre_ping=True)


def flights_query(day: date):
    start = datetime.combine(day, time(), timezone.utc)
    return select(flights).where(
        flights.c.departure >= start,
        flights.c.departure < start + timedelta(days=1),
    )


def read_flights(engine, day: date):
    # Соединение возвращается в пул до запросов к поставщикам.
    with engine.connect() as connection:
        return [dict(row) for row in connection.execute(flights_query(day)).mappings()]
