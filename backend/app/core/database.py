from functools import lru_cache
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from .config import settings

@lru_cache
def engine():
    url = settings().database_url.get_secret_value()
    if url.startswith('postgresql://'):
        url = url.replace('postgresql://', 'postgresql+psycopg://', 1)
    return create_engine(url, pool_pre_ping=True, pool_size=3, max_overflow=2,
                         connect_args={'sslmode': 'require', 'connect_timeout': 5, 'prepare_threshold': None})

def get_db():
    with Session(engine()) as session:
        yield session
