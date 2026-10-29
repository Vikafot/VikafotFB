import os
import time
from contextlib import asynccontextmanager
from datetime import date as Date
from typing import Annotated

import requests
from fastapi import FastAPI, Query
from fastapi.responses import JSONResponse
from pydantic import TypeAdapter, ValidationError
from sqlalchemy import text
from urllib3.util import Timeout

from app.db import make_engine, read_flights
from app.flights import Flight, build_routes

SUPPLIERS = [
    (f"P{i}", os.getenv(f"SUPPLIER_{i}_URL", f"http://localhost:{8000+i}"))
    for i in range(1, 4)
]
flight_list = TypeAdapter(list[Flight])


@asynccontextmanager
async def lifespan(app):
    app.state.engine = make_engine()
    try:
        with app.state.engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        yield
    finally:
        app.state.engine.dispose()


app = FastAPI(title="Синхронный поиск авиарейсов", lifespan=lifespan)


def fetch_supplier(url: str, day: Date) -> list[Flight] | None:
    deadline = time.perf_counter() + 2.0
    # Один общий бюджет для двух попыток и паузы, без автоматических retry.
    with requests.Session() as session:
        session.trust_env = False
        for attempt in range(2):
            remaining = deadline - time.perf_counter()
            if remaining <= 0:
                return None
            try:
                with session.get(f"{url}/flights", params={"date": day.isoformat()},
                                 timeout=Timeout(total=remaining),
                                 allow_redirects=False) as response:
                    response.raise_for_status()
                    if response.status_code != 200:
                        raise ValueError("Ожидался HTTP 200")
                    result = flight_list.validate_python(response.json())
                return result if time.perf_counter() <= deadline else None
            except requests.Timeout:
                return None
            except (requests.RequestException, ValueError, ValidationError):
                if attempt == 1 or deadline - time.perf_counter() <= 0.2:
                    return None
                time.sleep(0.2)
    return None


@app.get("/health")
def health():
    return {"status": "ok"}


Airport = Annotated[str, Query(pattern=r"^[A-Z]{3}$")]


@app.get("/search")
def search(origin: Airport, destination: Airport, date: Date):
    return search_sync(app.state.engine, origin, destination, date)


def search_sync(engine, origin, destination, date):
    started = time.perf_counter()
    if origin == destination:
        return JSONResponse(status_code=422, content={"detail": "Аэропорты должны отличаться"})
    local = flight_list.validate_python(read_flights(engine, date))
    results = [fetch_supplier(url, date) for _, url in SUPPLIERS]
    return search_response(local, results, origin, destination, date, started)


def search_response(local, results, origin, destination, date, started):
    all_flights = list(local)
    unavailable = []
    for (name, _), result in zip(SUPPLIERS, results):
        if result is None:
            unavailable.append(name)
        else:
            all_flights.extend(result)
    elapsed = lambda: round((time.perf_counter() - started) * 1000, 3)
    if len(unavailable) == len(SUPPLIERS) and not local:
        return JSONResponse(status_code=503, content={
            "detail": "Поиск временно недоступен", "routes": [],
            "unavailable_suppliers": unavailable, "processing_time_ms": elapsed(),
        })
    routes = build_routes(all_flights, origin, destination, date)
    return {"routes": routes, "unavailable_suppliers": unavailable,
            "processing_time_ms": elapsed()}
