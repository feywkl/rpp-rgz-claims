from app.db import Base, engine
from app import models  # noqa: F401


def main():
    Base.metadata.create_all(engine)
    print("Схема БД создана")


if __name__ == "__main__":
    main()
