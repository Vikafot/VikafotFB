"""Задача 4.1: async def с прежними блокирующими вызовами."""
from datetime import date as Date

from fastapi import FastAPI

from app.search import Airport, health as sync_health, lifespan, search_sync

app = FastAPI(title="Async с блокирующим кодом", lifespan=lifespan)


@app.get("/health")
async def health():
    return sync_health()


@app.get("/search")
async def search(origin: Airport, destination: Airport, date: Date):
    return search_sync(app.state.engine, origin, destination, date)
