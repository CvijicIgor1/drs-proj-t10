import pytest
from sqlalchemy.exc import IntegrityError

from app.models.users import Role
from app.repositories.users import UserRepository
from tests.factories import make_user


@pytest.fixture
def repo(session):
    return UserRepository()


def test_get_by_email_finds_both_forms(repo):
    user = repo.add(make_user(email="Pera@Example.com "))
    assert user.email == "pera@example.com"
    assert repo.get_by_email("pera@example.com") is user
    assert repo.get_by_email("  PERA@example.com ") is user
    assert repo.get_by_email("nema@example.com") is None


def test_duplicate_email_is_rejected(session, repo):
    repo.add(make_user(email="a@example.com"))
    with pytest.raises(IntegrityError):
        with session.begin_nested():
            repo.add(make_user(email="A@example.com"))


def test_email_exists(repo):
    user = repo.add(make_user(email="a@example.com"))
    assert repo.email_exists("A@example.com")
    assert not repo.email_exists("a@example.com", exclude_id=user.id)
    assert not repo.email_exists("b@example.com")


def test_search_by_name_surname_email_and_role(repo):
    repo.add(make_user(first_name="Marko", last_name="Markovic", email="marko@example.com"))
    repo.add(make_user(first_name="Ana", last_name="Anic", email="ana@example.com", role=Role.AUTOR))
    assert repo.search().total == 2
    assert repo.search("mark").total == 1
    assert repo.search("ANIC").total == 1
    assert repo.search("ana@").total == 1
    assert repo.search(role=Role.AUTOR).total == 1


def test_search_escapes_percent_sign(repo):
    repo.add(make_user())
    repo.add(make_user())
    assert repo.search("%").total == 0


def test_count_by_role(repo):
    repo.add(make_user())
    repo.add(make_user(role=Role.AUTOR))
    counts = repo.count_by_role()
    assert counts[Role.PLANINAR] == 1
    assert counts[Role.AUTOR] == 1
    assert counts[Role.ADMINISTRATOR] == 0