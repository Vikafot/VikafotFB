"""Нагрузка с независимым расписанием поступления запросов и проб /health."""
import argparse
import asyncio
import json
import math
import random
import time
from pathlib import Path

import httpx


def stats(samples, duration):
    latencies = sorted(ms for ms, _ in samples)

    def percentile(p):
        return round(latencies[max(0, math.ceil(p * len(latencies)) - 1)], 3) if latencies else None

    return {
        "requests": len(samples), "rps": round(len(samples) / duration, 3),
        "p50_ms": percentile(.50), "p95_ms": percentile(.95),
        "p99_ms": percentile(.99), "max_ms": round(max(latencies), 3) if latencies else None,
        "errors_pct": round(100 * sum(error for _, error in samples) / len(samples), 3) if samples else None,
    }


async def run(args):
    rng = random.Random(args.seed)
    search_samples, health_samples = [], []
    limits = httpx.Limits(max_connections=None, max_keepalive_connections=200)
    async with httpx.AsyncClient(base_url=args.url, timeout=args.timeout,
                                 limits=limits, trust_env=False) as client:
        start = time.perf_counter()
        measured_start = start + args.warmup
        end = measured_start + args.duration

        async def request(path, samples, params=None):
            sent = time.perf_counter()
            error = False
            try:
                response = await client.get(path, params=params)
                error = not response.is_success
            except httpx.HTTPError:
                error = True
            elapsed = (time.perf_counter() - sent) * 1000
            # Когорта определяется моментом отправки; завершения после окна
            # тоже учитываются. Запросы прогрева в статистику не попадают.
            if measured_start <= sent < end:
                samples.append((elapsed, error))

        params = {"origin": args.origin, "destination": args.destination, "date": args.date}

        async def closed_client():
            while time.perf_counter() < end:
                await request("/search", search_samples, params)

        async def scheduled(path, samples, exponential=False):
            pending = set()
            next_at = start
            try:
                while True:
                    interval = rng.expovariate(args.rate) if exponential else .1
                    if exponential:
                        next_at += interval
                    if next_at >= end:
                        break
                    await asyncio.sleep(max(0, next_at - time.perf_counter()))
                    if time.perf_counter() >= end:
                        break
                    task = asyncio.create_task(request(path, samples, params if exponential else None))
                    pending.add(task)
                    task.add_done_callback(pending.discard)
                    if not exponential:
                        next_at += interval
                if pending:
                    await asyncio.gather(*pending)
            finally:
                for task in pending:
                    task.cancel()

        workers = ([closed_client() for _ in range(args.clients)] if args.mode == "closed"
                   else [scheduled("/search", search_samples, exponential=True)])
        await asyncio.gather(*workers, scheduled("/health", health_samples))

    result = {
        "mode": args.mode, "clients": args.clients if args.mode == "closed" else None,
        "target_rps": args.rate if args.mode == "open" else None,
        "duration_s": args.duration, "warmup_s": args.warmup, "timeout_s": args.timeout,
        "date": args.date, "origin": args.origin, "destination": args.destination,
        "wall_time_s": round(time.perf_counter() - start, 3),
        "search": stats(search_samples, args.duration),
        "health": stats(health_samples, args.duration),
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--mode", choices=["closed", "open"], default="closed")
    parser.add_argument("--clients", type=int, default=1)
    parser.add_argument("--rate", type=float, default=5)
    parser.add_argument("--duration", type=float, default=60)
    parser.add_argument("--warmup", type=float, default=10)
    parser.add_argument("--timeout", type=float, default=30)
    parser.add_argument("--date", default="2026-10-29")
    parser.add_argument("--origin", default="OVB")
    parser.add_argument("--destination", default="SVO")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if min(args.clients, args.rate, args.duration, args.timeout) <= 0 or args.warmup < 0:
        parser.error("Параметры должны быть положительными, прогрев — неотрицательным")
    return args


if __name__ == "__main__":
    asyncio.run(run(parse_args()))
