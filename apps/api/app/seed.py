"""Fake demo data, rebuilt from scratch on every API start in DEMO_MODE; `python -m app.seed` does it by hand."""

import secrets

from sqlalchemy import Engine
from sqlmodel import Session, SQLModel

from app.models import Restaurant, Role, User

DEMO_TOKEN_BYTES = 24

# (restaurant, manager, workers). Lunch-heavy vs dinner-heavy shows up once demand is seeded (#9).
SEED = [
    ("Mercado Lunch Bar", "Ana Ruiz", ["Luis Gómez", "Marta Vidal", "Pablo Sanz"]),
    ("Noche Bistro", "Carmen Ortega", ["Diego Romero", "Elena Navarro", "Hugo Molina"]),
]


def seed(engine: Engine) -> None:
    """Drop every table, recreate it and insert the demo data. Fresh demo tokens on each run."""
    SQLModel.metadata.drop_all(engine)
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        for restaurant_name, manager, workers in SEED:
            restaurant = Restaurant(name=restaurant_name)
            session.add(restaurant)
            session.flush()  # assigns restaurant.id
            people = [(manager, Role.manager)] + [(worker, Role.worker) for worker in workers]
            session.add_all(
                User(
                    name=name,
                    role=role,
                    restaurant_id=restaurant.id,
                    demo_token=secrets.token_urlsafe(DEMO_TOKEN_BYTES),
                )
                for name, role in people
            )
        session.commit()


if __name__ == "__main__":
    from app.db import engine

    seed(engine)
