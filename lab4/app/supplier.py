import asyncio
import os
import random
from datetime import date as Date

from fastapi import FastAPI, HTTPException

from app.flights import Flight, generate_flights

app = FastAPI(title="Заглушка поставщика")
CARRIER = os.getenv("CARRIER", "P1")
DELAY_MS = float(os.getenv("DELAY_MS", "300"))
JITTER = float(os.getenv("JITTER", "0.3"))
ERROR_RATE = float(os.getenv("ERROR_RATE", "0.05"))
SLOW_RATE = float(os.getenv("SLOW_RATE", "0"))
FLIGHT_COUNT = int(os.getenv("FLIGHT_COUNT", "500"))
if not (0 <= ERROR_RATE <= 1 and 0 <= SLOW_RATE <= 1 and
        ERROR_RATE + SLOW_RATE <= 1 and 0 <= JITTER <= 1 and
        DELAY_MS >= 0 and FLIGHT_COUNT > 0):
    raise ValueError("Некорректные параметры поставщика")


@app.get("/health")
async def health():
    return {"status": "ok", "carrier": CARRIER}


@app.get("/flights", response_model=list[Flight])
async def get_flights(date: Date):
    outcome = random.random()
    delay = (3.0 if ERROR_RATE <= outcome < ERROR_RATE + SLOW_RATE
             else DELAY_MS / 1000 * random.uniform(1 - JITTER, 1 + JITTER))
    await asyncio.sleep(delay)
    if outcome < ERROR_RATE:
        raise HTTPException(500, "Ошибка поставщика")
    return generate_flights(date, CARRIER, FLIGHT_COUNT)
