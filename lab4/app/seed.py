import argparse
from datetime import date, timedelta

from sqlalchemy.dialects.postgresql import insert

from app.db import flights, make_engine, metadata
from app.flights import generate_flights


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--start-date", type=date.fromisoformat, default=date(2026, 10, 29))
    parser.add_argument("--days", type=int, default=120)
    args = parser.parse_args()
    if args.days < 1:
        parser.error("--days должен быть положительным")
    engine = make_engine()
    try:
        metadata.create_all(engine)
        with engine.begin() as connection:
            for offset in range(args.days):
                day = args.start_date + timedelta(days=offset)
                rows = [f.model_dump() for f in generate_flights(day, "OWN", 1500)]
                connection.execute(insert(flights).on_conflict_do_nothing(
                    constraint="uq_flight"), rows)
        print(f"Загружено: {args.days} дней × 1500 рейсов; повторный запуск без дубликатов")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
