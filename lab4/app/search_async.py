"""Задача 4.2: параллельное ожидание БД и трёх поставщиков."""
import asyncio
import os
import time
from contextlib import asynccontextmanager
from datetime import date as Date

import httpx
from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.db import flights_query
from app.search import Airport, SUPPLIERS, flight_list, search_response


@asynccontextmanager
async def lifespan(app):
    url = os.getenv("DATABASE_URL", "postgresql+asyncpg://app:app@localhost:5432/flights")
    url = url.replace("postgresql+psycopg://", "postgresql+asyncpg://")
    engine = create_async_engine(url, pool_size=10, max_overflow=0, pool_pre_ping=True)
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
        async with httpx.AsyncClient(timeout=None, trust_env=False) as client:
            app.state.engine = engine
            app.state.client = client
            yield
    finally:
        await engine.dispose()


app = FastAPI(title="Асинхронный поиск", lifespan=lifespan)


async def read_local(engine, day):
    async with engine.connect() as connection:
        rows = (await connection.execute(flights_query(day))).mappings().all()
    return flight_list.validate_python([dict(row) for row in rows])


async def fetch_supplier(client, url, day):
    try:
        async with asyncio.timeout(2):
            for attempt in range(2):
                try:
                    response = await client.get(f"{url}/flights", params={"date": day.isoformat()})
                    response.raise_for_status()
                    if response.status_code != 200:
                        raise ValueError("Ожидался HTTP 200")
                    return flight_list.validate_python(response.json())
                except (httpx.HTTPError, ValueError):
                    if attempt == 0:
                        await asyncio.sleep(.2)
    except TimeoutError:
        pass
    return None


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/search")
async def search(origin: Airport, destination: Airport, date: Date):
    started = time.perf_counter()
    if origin == destination:
        raise HTTPException(422, "Аэропорты должны отличаться")
    local, *results = await asyncio.gather(
        read_local(app.state.engine, date),
        *(fetch_supplier(app.state.client, url, date) for _, url in SUPPLIERS),
    )
    return search_response(local, results, origin, destination, date, started)
