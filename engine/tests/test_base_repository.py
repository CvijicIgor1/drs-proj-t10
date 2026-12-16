import pytest
from sqlalchemy import select
from sqlalchemy.engine import make_url

from app.repositories.base import BaseRepository
from app.utils.db import transaction
from tests.conftest import _test_database_url
from tests.factories import make_repository_item
from tests.models import RepositoryItem


class ItemRepository(BaseRepository[RepositoryItem]):
    model = RepositoryItem


@pytest.fixture
def repo(session):
    repository = ItemRepository()
    assert repository.count() == 0
    return repository


def test_app_uses_test_database_configuration(app):
    assert app.config["TESTING"] is True
    database_url = make_url(app.config["SQLALCHEMY_DATABASE_URI"])
    assert database_url.database.endswith("_test")


def test_test_database_url_rejects_sqlite(monkeypatch):
    monkeypatch.setenv("TEST_DATABASE_URL", "sqlite:///planinarska_test")
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(RuntimeError, match="require PostgreSQL"):
        _test_database_url()


def test_test_database_url_rejects_database_without_test_suffix(monkeypatch):
    monkeypatch.setenv("TEST_DATABASE_URL", "postgresql://user:pass@localhost:5432/planinarska")
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(RuntimeError, match="must end with '_test'"):
        _test_database_url()


def test_test_database_url_rejects_development_database(monkeypatch):
    database_url = "postgresql://user:pass@localhost:5432/planinarska_test"
    monkeypatch.setenv("TEST_DATABASE_URL", database_url)
    monkeypatch.setenv("DATABASE_URL", "postgresql://other:secret@localhost/planinarska_test")

    with pytest.raises(RuntimeError, match="must not point to the development database"):
        _test_database_url()


def test_get_add_delete_and_count(repo):
    assert repo.get(99999) is None

    item = repo.add(make_repository_item("first"))
    assert item.id is not None
    assert repo.get(item.id).name == "first"
    assert repo.count() == 1

    repo.delete(item)
    assert repo.get(item.id) is None
    assert repo.count() == 0


def test_paginate(repo):
    for name in ("first", "second", "third"):
        repo.add(make_repository_item(name))

    statement = select(RepositoryItem).order_by(RepositoryItem.id)
    first_page = repo.paginate(statement, page=1, per_page=2)
    last_page = repo.paginate(statement, page=2, per_page=2)
    empty_page = repo.paginate(statement, page=3, per_page=2)

    assert [item.name for item in first_page.items] == ["first", "second"]
    assert [item.name for item in last_page.items] == ["third"]
    assert empty_page.items == []
    assert first_page.total == last_page.total == empty_page.total == 3
    assert (last_page.page, last_page.per_page) == (2, 2)

    with pytest.raises(ValueError):
        repo.paginate(statement, page=0, per_page=2)
    with pytest.raises(ValueError):
        repo.paginate(statement, page=1, per_page=0)


def test_transaction_commits(repo):
    with transaction():
        item = repo.add(make_repository_item("committed"))
        item_id = item.id

    assert repo.get(item_id).name == "committed"


def test_transaction_rolls_back_on_error(repo):
    with pytest.raises(ValueError, match="simulated failure"):
        with transaction():
            repo.add(make_repository_item("not retained"))
            raise ValueError("simulated failure")

    assert repo.count() == 0