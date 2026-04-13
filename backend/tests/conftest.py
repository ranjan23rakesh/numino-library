"""Test fixtures.

Tests run against the same Postgres instance that serves the app, but
inside their own database (`library_test`). The schema is created from
`Base.metadata` at the start of the session and each test wraps its work
in a transaction that is rolled back afterwards for isolation.
"""
from collections.abc import Generator
from urllib.parse import urlparse, urlunparse

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_db
from app.core.config import settings
from app.main import app
from app.models import Base


def _test_database_url() -> str:
    parsed = urlparse(settings.DATABASE_URL)
    path = (parsed.path or "/library").rstrip("/")
    new_path = f"{path}_test"
    return urlunparse(parsed._replace(path=new_path))


def _ensure_test_database(admin_url: str, test_db_name: str) -> None:
    admin_engine = create_engine(admin_url, isolation_level="AUTOCOMMIT")
    with admin_engine.connect() as conn:
        exists = conn.execute(
            text("SELECT 1 FROM pg_database WHERE datname = :name"),
            {"name": test_db_name},
        ).scalar()
        if not exists:
            conn.execute(text(f'CREATE DATABASE "{test_db_name}"'))
    admin_engine.dispose()


@pytest.fixture(scope="session")
def engine() -> Generator[Engine, None, None]:
    test_url = _test_database_url()
    parsed = urlparse(test_url)
    test_db_name = parsed.path.lstrip("/")
    admin_url = urlunparse(parsed._replace(path="/postgres"))

    _ensure_test_database(admin_url, test_db_name)

    eng = create_engine(test_url, future=True)

    with eng.connect() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS citext"))
        conn.commit()

    Base.metadata.drop_all(eng)
    Base.metadata.create_all(eng)

    yield eng

    eng.dispose()


@pytest.fixture()
def db_session(engine: Engine) -> Generator[Session, None, None]:
    connection = engine.connect()
    transaction = connection.begin()
    TestSession = sessionmaker(bind=connection, autoflush=False, autocommit=False, future=True)
    session = TestSession()

    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    def _override_get_db() -> Generator[Session, None, None]:
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
