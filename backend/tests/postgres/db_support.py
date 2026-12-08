"""Only use a fresh, dedicated local database. Never read DATABASE_URL."""
import os
from pathlib import Path
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from app.core.transactions import transaction

ROOT = Path(__file__).resolve().parents[3]

def setup_engine():
    raw = os.environ.get('CRISISMESH_TEST_DATABASE_URL', '')
    if not raw:
        raise RuntimeError('Set CRISISMESH_TEST_DATABASE_URL to the disposable database')
    url = make_url(raw)
    if (url.drivername != 'postgresql+psycopg' or url.host not in ('127.0.0.1', 'localhost')
            or url.database != 'crisismesh_test' or url.username != 'cm_test'
            or url.port != 55432 or url.query):
        raise RuntimeError('Refusing non-test database URL')
    engine = create_engine(url, connect_args={'connect_timeout': 5, 'options': '-c statement_timeout=10000 -c lock_timeout=5000'})
    try:
        with engine.begin() as conn:
            if conn.execute(text("SELECT to_regclass('public.profiles') IS NOT NULL OR to_regclass('auth.users') IS NOT NULL")).scalar_one():
                raise RuntimeError('Database is not fresh; recreate disposable container')
            conn.exec_driver_sql('CREATE SCHEMA auth; CREATE SCHEMA extensions; CREATE TABLE auth.users(id uuid PRIMARY KEY); CREATE ROLE anon NOLOGIN; CREATE ROLE authenticated NOLOGIN')
            # The image preinstalls PostGIS in public. Recreate only in this fresh test DB.
            conn.exec_driver_sql('DROP EXTENSION IF EXISTS postgis_tiger_geocoder; DROP EXTENSION IF EXISTS postgis_topology; DROP EXTENSION IF EXISTS postgis; CREATE EXTENSION postgis WITH SCHEMA extensions')
        migration = (ROOT / 'supabase/migrations/001_initial_schema.sql').read_text(encoding='utf-8')
        with engine.connect().execution_options(isolation_level='AUTOCOMMIT') as conn:
            with conn.connection.driver_connection.cursor() as cursor:
                cursor.execute(migration)
        return engine
    except BaseException:
        engine.dispose()
        raise

def report(engine):
    with transaction(engine) as db:
        return db.execute(text("INSERT INTO public.reports(description,latitude,longitude) VALUES ('Test flood',6.9,79.9) RETURNING id")).scalar_one()

def profile(engine, role='admin'):
    with transaction(engine) as db:
        uid = db.execute(text('INSERT INTO auth.users VALUES (gen_random_uuid()) RETURNING id')).scalar_one()
        db.execute(text('INSERT INTO public.profiles(id,role) VALUES (:id,CAST(:role AS public.user_role))'), {'id':uid,'role':role})
        return uid
