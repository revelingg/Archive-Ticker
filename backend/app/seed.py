"""Run the local catalog seed as one transaction."""

from app.core.database import engine
from app.repositories.seed import seed

if __name__ == "__main__":
    with engine().begin() as db:
        seed(db)
