from contextlib import contextmanager
from sqlalchemy.orm import Session
from .database import engine

@contextmanager
def transaction(bind=None):
    """Own a fresh session; pass it to all participating repositories."""
    with Session(bind if bind is not None else engine()) as db:
        with db.begin():
            yield db
