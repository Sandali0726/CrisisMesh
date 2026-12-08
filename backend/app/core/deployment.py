"""Container startup preflight; never print configuration values."""
from urllib.parse import urlsplit
from sqlalchemy.engine import make_url
from .config import settings

def validate(cfg):
    url = make_url(cfg.database_url.get_secret_value())
    if url.drivername not in ('postgresql','postgresql+psycopg') or not all((url.host,url.username,url.password,url.database)):
        raise ValueError('Invalid database configuration')
    if cfg.supabase_url.scheme != 'https' or not cfg.supabase_publishable_key.get_secret_value().strip():
        raise ValueError('Invalid authentication configuration')
    origins = cfg.cors_origins.split(',')
    for origin in origins:
        p = urlsplit(origin.strip())
        if p.scheme not in ('http','https') or not p.hostname or p.username or p.password or p.path or p.query or p.fragment or '*' in origin:
            raise ValueError('Invalid CORS origin')

if __name__ == '__main__':
    try:
        validate(settings())
    except Exception:
        raise SystemExit('Deployment configuration invalid; check database, auth and CORS settings.') from None
