"""RatingRepository (#41)."""
from decimal import Decimal

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.models import Rating
from app.repositories.rating_repository import RatingRepository
from tests.factories import make_massif, make_rating, make_trail, make_user
from tests.query_count import count_queries


@pytest.fixture
def repo(session):
    return RatingRepository()


@pytest.fixture
def author(session):
    user = make_user(role="autor")
    session.add(user)
    session.flush()
    return user


@pytest.fixture
def hikers(session):
    users = [make_user() for _ in range(3)]
    session.add_all(users)
    session.flush()
    return users


@pytest.fixture
def massif(session):
    massif = make_massif()
    session.add(massif)
    session.flush()
    return massif


@pytest.fixture
def trails(session, author, massif):
    trails = [make_trail(author, massif, name=f"Staza {i}") for i in range(2)]
    session.add_all(trails)
    session.flush()
    return trails


def _count(session):
    return session.execute(select(func.count()).select_from(Rating)).scalar_one()


# --- upsert ---

def test_upsert_creates_rating(session, repo, hikers, trails):
    rating = repo.upsert(hikers[0].id, trails[0].id, 4)

    assert isinstance(rating, Rating)
    assert rating.id is not None
    assert rating.value == 4
    assert rating.user_id == hikers[0].id
    assert rating.trail_id == trails[0].id
    assert _count(session) == 1


def test_second_upsert_changes_rating_and_returns_new_value(session, repo, hikers, trails):
    first = repo.upsert(hikers[0].id, trails[0].id, 3)
    # Stara ocena je učitana u sesiju; upsert mora da vrati novu vrednost, ne staru
    loaded = repo.get_for_user(hikers[0].id, trails[0].id)
    assert loaded.value == 3

    second = repo.upsert(hikers[0].id, trails[0].id, 5)

    assert second.value == 5
    assert second.id == first.id
    assert loaded.value == 5
    assert _count(session) == 1

    session.expire_all()
    assert repo.get_for_user(hikers[0].id, trails[0].id).value == 5


def test_upsert_keeps_ratings_of_other_users_and_trails(session, repo, hikers, trails):
    repo.upsert(hikers[0].id, trails[0].id, 2)
    repo.upsert(hikers[1].id, trails[0].id, 4)
    repo.upsert(hikers[0].id, trails[1].id, 5)
    repo.upsert(hikers[0].id, trails[0].id, 1)

    assert _count(session) == 3
    assert repo.get_for_user(hikers[1].id, trails[0].id).value == 4
    assert repo.get_for_user(hikers[0].id, trails[1].id).value == 5
    assert repo.get_for_user(hikers[0].id, trails[0].id).value == 1


@pytest.mark.parametrize("value", [0, 6])
def test_upsert_rejects_invalid_value(session, repo, hikers, trails, value):
    with pytest.raises(IntegrityError):
        with session.begin_nested():
            repo.upsert(hikers[0].id, trails[0].id, value)

    assert _count(session) == 0


# --- get_for_user ---

def test_get_for_user(session, repo, hikers, trails):
    session.add(make_rating(hikers[0], trails[0], value=4))
    session.flush()

    assert repo.get_for_user(hikers[0].id, trails[0].id).value == 4
    assert repo.get_for_user(hikers[1].id, trails[0].id) is None
    assert repo.get_for_user(hikers[0].id, trails[1].id) is None


# --- stats_for_trails ---

def test_stats_for_trails(session, repo, hikers, trails):
    session.add_all([
        make_rating(hikers[0], trails[0], value=4),
        make_rating(hikers[1], trails[0], value=5),
    ])
    session.flush()

    stats = repo.stats_for_trails([trails[0].id, trails[1].id])

    assert stats == {
        trails[0].id: {"average": Decimal("4.5"), "count": 2},
        trails[1].id: {"average": None, "count": 0},
    }


def test_stats_for_trails_with_empty_list_does_not_query(repo):
    result = {}
    assert count_queries(lambda: result.update(repo.stats_for_trails([]))) == 0
    assert result == {}


@pytest.mark.parametrize("count", [2, 20])
def test_stats_for_trails_uses_one_query(session, repo, author, massif, hikers, count):
    trails = [make_trail(author, massif, name=f"Staza {i}") for i in range(count)]
    session.add_all(trails)
    session.flush()
    session.add_all([make_rating(hikers[i % 3], trail, value=3) for i, trail in enumerate(trails)])
    session.flush()

    assert count_queries(lambda: repo.stats_for_trails([t.id for t in trails])) == 1


# --- average_for_author ---

def test_average_for_author_is_average_of_all_ratings(session, repo, author, hikers, trails):
    # Staza 0: jedna ocena 5. Staza 1: ocene 1 i 3.
    # Prosek svih ocena je 3; prosek proseka po stazama bio bi 3.5.
    session.add_all([
        make_rating(hikers[0], trails[0], value=5),
        make_rating(hikers[0], trails[1], value=1),
        make_rating(hikers[1], trails[1], value=3),
    ])
    session.flush()

    assert repo.average_for_author(author.id) == Decimal("3")


def test_average_for_author_ignores_other_authors(session, repo, author, massif, hikers, trails):
    other_author = make_user(role="autor")
    other_trail = make_trail(other_author, massif, name="Tuđa staza")
    session.add_all([
        make_rating(hikers[0], trails[0], value=4),
        make_rating(hikers[0], other_trail, value=1),
    ])
    session.flush()

    assert repo.average_for_author(author.id) == Decimal("4")
    assert repo.average_for_author(other_author.id) == Decimal("1")


def test_average_for_author_without_ratings_is_none(repo, author, trails):
    assert repo.average_for_author(author.id) is None


def test_average_for_author_without_trails_is_none(repo, hikers):
    assert repo.average_for_author(hikers[0].id) is None
