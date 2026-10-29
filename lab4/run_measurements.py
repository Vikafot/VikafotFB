"""Запуск из каталога lab4 после docker compose up --build -d --wait."""
import argparse
import csv
import json
import subprocess
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"


def load_command(*extra):
    return [sys.executable, "load_test.py", *extra]


def wait_ready(url):
    """После тайм-аутов на клиенте сервер ещё может обрабатывать очередь."""
    deadline = time.perf_counter() + 180
    consecutive = 0
    with httpx.Client(base_url=url, timeout=30, trust_env=False) as client:
        while time.perf_counter() < deadline:
            started = time.perf_counter()
            try:
                response = client.get("/health")
                fast = response.is_success and time.perf_counter() - started < .1
            except httpx.HTTPError:
                fast = False
            consecutive = consecutive + 1 if fast else 0
            if consecutive >= 3:
                return
            time.sleep(1)
    raise RuntimeError("Сервис не восстановился после предыдущей нагрузки за 180 с")


def write_table():
    rows = []
    for mode, value in [("closed", 1), ("closed", 10), ("closed", 40), ("closed", 80), ("open", 5)]:
        path = RESULTS / f"sync_{mode}_{value}.json"
        if not path.exists():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        s, h = data["search"], data["health"]
        rows.append(["sync", f"{mode} {value}", s['rps'], s['p50_ms'], s['p95_ms'],
                     s['p99_ms'], s['max_ms'], s['errors_pct'], h['p95_ms']])
    with (RESULTS / "table3.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["version", "mode", "rps", "p50_ms", "p95_ms", "p99_ms",
                         "max_ms", "errors_pct", "health_p95_ms"])
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pid", type=int, help="PID локального uvicorn; без параметра используется Docker")
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--only", choices=["all", "load", "open", "profiles"], default="all")
    args = parser.parse_args()
    RESULTS.mkdir(exist_ok=True)
    cases = [("closed", 1), ("closed", 10), ("closed", 40), ("closed", 80), ("open", 5)]
    if args.only == "profiles":
        cases = []
    elif args.only == "open":
        cases = [("open", 5)]
    for mode, value in cases:
        wait_ready(args.url)
        name = f"sync_{mode}_{value}"
        output = RESULTS / f"{name}.json"
        subprocess.run(load_command("--url", args.url, "--mode", mode,
                       "--clients" if mode == "closed" else "--rate", str(value),
                       "--output", str(output)), cwd=ROOT, check=True)
        write_table()

    if args.only in ("load", "open"):
        return
    for idle in (False, True):
        wait_ready(args.url)
        name = "profile_idle" if idle else "profile_active"
        with (RESULTS / f"{name}.log").open("w", encoding="utf-8") as log:
            # 80 с нагрузки: 10 с прогрев, 60 с профиль, запас на запуск.
            process = subprocess.Popen(load_command("--url", args.url, "--clients", "10", "--duration", "80"),
                                       cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
            try:
                time.sleep(10)
                command = ([str(Path(sys.executable).with_name("py-spy.exe" if sys.platform == "win32" else "py-spy")),
                            "record", "--pid", str(args.pid), "--output", str(RESULTS / f"{name}.svg")]
                           if args.pid else
                           ["docker", "compose", "exec", "-T", "search", "py-spy", "record",
                            "--pid", "1", "--output", f"/results/{name}.svg"])
                command += ["--duration", "60", "--format", "flamegraph"]
                if idle:
                    command.append("--idle")
                subprocess.run(command, cwd=ROOT, check=True)
            finally:
                code = process.wait()
            if code:
                raise RuntimeError(f"Нагрузочный скрипт завершился с кодом {code}")
    print("Результаты сохранены в", RESULTS)


if __name__ == "__main__":
    main()
