from pathlib import Path

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from flask_migrate import downgrade, upgrade
from sqlalchemy import inspect, text

from app import create_app
from app.extensions import db
from tests.conftest import _ensure_test_database, _test_database_url

MIGRATIONS_DIR = str(Path(__file__).resolve().parents[1] / "migrations")

TABLES = {
    "users", "role_requests", "massifs", "trails", "trail_steps",
    "ratings", "favorites", "follows", "comments", "hike_logs", "notifications",
}


@pytest.fixture
def migration_app():
    """Aplikacija nad posebnom, praznom bazom, da ne dira tabele ostalih testova."""
    base_url = _test_database_url()
    url = base_url.set(database=base_url.database.removesuffix("_test") + "_migrations_test")
    _ensure_test_database(url)

    application = create_app({
        "SECRET_KEY": "test-secret",
        "JWT_SECRET_KEY": "test-jwt-secret",
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": url.render_as_string(hide_password=False),
    })

    with application.app_context():
        with db.engine.begin() as connection:
            connection.execute(text("DROP SCHEMA public CASCADE"))
            connection.execute(text("CREATE SCHEMA public"))
        yield application
        db.session.remove()
        db.engine.dispose()


def _tables():
    return set(inspect(db.engine).get_table_names()) - {"alembic_version"}


def _massif_count():
    with db.engine.connect() as connection:
        return connection.execute(text("SELECT count(*) FROM massifs")).scalar_one()


def test_upgrade_downgrade_upgrade(migration_app):
    upgrade(directory=MIGRATIONS_DIR)
    assert _tables() == TABLES
    assert _massif_count() == 12

    # Ponovljeni upgrade ne sme da duplira masive.
    upgrade(directory=MIGRATIONS_DIR)
    assert _massif_count() == 12

    downgrade(directory=MIGRATIONS_DIR, revision="base")
    assert _tables() == set()

    upgrade(directory=MIGRATIONS_DIR)
    assert _tables() == TABLES
    assert _massif_count() == 12


def test_migration_matches_models(migration_app):
    upgrade(directory=MIGRATIONS_DIR)
    with db.engine.connect() as connection:
        context = MigrationContext.configure(connection, opts={
            "compare_type": True,
            # Pomoćne tabele iz tests/models.py nisu deo migracije.
            "include_object": lambda obj, name, type_, reflected, compare_to: (
                type_ != "table" or reflected or name in TABLES
            ),
        })
        assert compare_metadata(context, db.metadata) == []


def test_check_constraints_match_models(migration_app):
    """Proverava da migracija i modeli imaju CHECK ograničenja istih naziva."""
    query = text(
        "SELECT conname FROM pg_constraint "
        "WHERE contype = 'c' AND connamespace = 'public'::regnamespace"
    )

    def names():
        with db.engine.connect() as connection:
            return set(connection.execute(query).scalars())

    upgrade(directory=MIGRATIONS_DIR)
    from_migration = names()
    downgrade(directory=MIGRATIONS_DIR, revision="base")
    db.metadata.create_all(db.engine, tables=[db.metadata.tables[t] for t in TABLES])

    assert from_migration == names()


def test_journal_migration_keeps_existing_data(migration_app):
    """Migracija dnevnika (#42) dodaje dve tabele na postojeću bazu i ne dira ostale podatke."""
    upgrade(directory=MIGRATIONS_DIR, revision="4318db30c97b")
    with db.engine.begin() as connection:
        connection.execute(text("INSERT INTO massifs (name) VALUES ('Probni masiv')"))
    assert _tables() == TABLES - {"hike_logs", "notifications"}

    upgrade(directory=MIGRATIONS_DIR)
    assert _tables() == TABLES
    assert _massif_count() == 13

    downgrade(directory=MIGRATIONS_DIR, revision="4318db30c97b")
    assert _tables() == TABLES - {"hike_logs", "notifications"}
    assert _massif_count() == 13
