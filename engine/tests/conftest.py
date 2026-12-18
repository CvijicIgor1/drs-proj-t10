import os

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import scoped_session, sessionmaker

from app import create_app
from app.extensions import db
from tests.models import RepositoryItem


@pytest.fixture
def web_app():
    return create_app({
        "SECRET_KEY": "web-test-secret",
        "JWT_SECRET_KEY": "web-test-jwt-secret",
        "TESTING": True,
        "PROPAGATE_EXCEPTIONS": False,
        "SQLALCHEMY_DATABASE_URI": (
            "postgresql+psycopg2://test:test@localhost/web_tests_test"
        ),
        "CLIENT_URL": "http://localhost:5173, https://example.test",
        "REDIS_URL": "redis://localhost:6379/0",
    })


def _database_identity(url):
    return (
        url.get_backend_name(),
        (url.host or "").lower(),
        url.port or 5432,
        url.database,
    )


def _test_database_url():
    database_url = os.getenv("TEST_DATABASE_URL")
    if not database_url:
        raise RuntimeError("TEST_DATABASE_URL must point to a dedicated PostgreSQL test database")

    url = make_url(database_url)
    if url.get_backend_name() != "postgresql":
        raise RuntimeError("Tests require PostgreSQL; SQLite is not supported")
    if not url.database or not url.database.endswith("_test"):
        raise RuntimeError("The test database name must end with '_test'")

    development_database_url = os.getenv("DATABASE_URL")
    if development_database_url:
        development_url = make_url(development_database_url)
        if _database_identity(url) == _database_identity(development_url):
            raise RuntimeError("TEST_DATABASE_URL must not point to the development database")

    return url


def _ensure_test_database(url):
    admin_engine = create_engine(
        url.set(database="postgres"),
        isolation_level="AUTOCOMMIT",
    )
    try:
        with admin_engine.connect() as connection:
            exists = connection.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :database_name"),
                {"database_name": url.database},
            ).scalar_one_or_none()
            if not exists:
                quoted_database_name = connection.dialect.identifier_preparer.quote(url.database)
                connection.exec_driver_sql(f"CREATE DATABASE {quoted_database_name}")
    finally:
        admin_engine.dispose()


@pytest.fixture(scope="session")
def app():
    test_database_url = _test_database_url()
    _ensure_test_database(test_database_url)

    application = create_app({
        "SECRET_KEY": "test-secret",
        "JWT_SECRET_KEY": "test-jwt-secret",
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": test_database_url.render_as_string(hide_password=False),
    })

    with application.app_context():
        db.drop_all()
        db.create_all()

    yield application

    with application.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def session(app):
    with app.app_context():
        connection = db.engine.connect()
        outer_transaction = connection.begin()
        original_session = db.session
        test_session = scoped_session(sessionmaker(
            bind=connection,
            join_transaction_mode="create_savepoint",
        ))
        db.session = test_session

        try:
            yield test_session
        finally:
            test_session.remove()
            db.session = original_session
            outer_transaction.rollback()
            connection.close()