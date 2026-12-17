from app.database import Base, engine
from app.models import Application, History


def main():
    Base.metadata.create_all(engine, tables=[Application.__table__, History.__table__])


if __name__ == '__main__':
    main()
