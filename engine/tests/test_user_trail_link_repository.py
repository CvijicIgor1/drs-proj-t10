"""FavoriteRepository i FollowRepository (#41).

Zajedničke metode iz UserTrailLinkRepository testiraju se za oba repozitorijuma.
"""
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import func, select

from app.models import Favorite, Follow
from app.repositories.user_trail_link_repository import FavoriteRepository, FollowRepository
from tests.factories import make_favorite, make_follow, make_massif, make_trail, make_user
from tests.query_count import count_queries

LINKS = pytest.mark.parametrize("repo_class, model, factory", [
    (FavoriteRepository, Favorite, make_favorite),
    (FollowRepository, Follow, make_follow),
], ids=["favorite", "follow"])

BASE_TIME = datetime(2026, 6, 1, 8, 0, tzinfo=UTC)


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
    trails = [make_trail(author, massif, name=f"Staza {i}") for i in range(3)]
    session.add_all(trails)
    session.flush()
    return trails


def _count(session, model):
    return session.execute(select(func.count()).select_from(model)).scalar_one()


# --- link, unlink, is_linked ---

@LINKS
def test_link_creates_link_once(session, repo_class, model, factory, hikers, trails):
    repo = repo_class()

    assert repo.link(hikers[0].id, trails[0].id) is True
    assert repo.link(hikers[0].id, trails[0].id) is False

    assert _count(session, model) == 1
    assert repo.get((hikers[0].id, trails[0].id)) is not None


@LINKS
def test_unlink_removes_link_and_can_be_repeated(session, repo_class, model, factory, hikers, trails):
    repo = repo_class()
    repo.link(hikers[0].id, trails[0].id)
    repo.link(hikers[1].id, trails[0].id)

    assert repo.unlink(hikers[0].id, trails[0].id) is True
    assert repo.unlink(hikers[0].id, trails[0].id) is False

    assert _count(session, model) == 1
    assert repo.is_linked(hikers[1].id, trails[0].id)


@LINKS
def test_unlink_without_link_returns_false(repo_class, model, factory, hikers, trails):
    assert repo_class().unlink(hikers[0].id, trails[0].id) is False


@LINKS
def test_link_again_after_unlink(session, repo_class, model, factory, hikers, trails):
    repo = repo_class()
    repo.link(hikers[0].id, trails[0].id)
    repo.unlink(hikers[0].id, trails[0].id)

    assert repo.link(hikers[0].id, trails[0].id) is True
    assert _count(session, model) == 1


@LINKS
def test_is_linked(session, repo_class, model, factory, hikers, trails):
    repo = repo_class()
    assert repo.is_linked(hikers[0].id, trails[0].id) is False

    session.add(factory(hikers[0], trails[0]))
    session.flush()

    assert repo.is_linked(hikers[0].id, trails[0].id) is True
    assert repo.is_linked(hikers[1].id, trails[0].id) is False
    assert repo.is_linked(hikers[0].id, trails[1].id) is False


@LINKS
def test_unlink_removes_loaded_object_from_session(session, repo_class, model, factory, hikers, trails):
    repo = repo_class()
    link = factory(hikers[0], trails[0])
    session.add(link)
    session.flush()

    repo.unlink(hikers[0].id, trails[0].id)

    assert repo.is_linked(hikers[0].id, trails[0].id) is False
    assert repo.get((hikers[0].id, trails[0].id)) is None


def test_favorite_and_follow_do_not_affect_each_other(session, hikers, trails):
    favorites, follows = FavoriteRepository(), FollowRepository()
    favorites.link(hikers[0].id, trails[0].id)

    assert follows.is_linked(hikers[0].id, trails[0].id) is False
    assert follows.unlink(hikers[0].id, trails[0].id) is False
    assert favorites.is_linked(hikers[0].id, trails[0].id) is True


# --- list_trails ---

@LINKS
def test_list_trails_returns_last_added_first(session, repo_class, model, factory, hikers, trails):
    session.add_all([
        factory(hikers[0], trails[0], created_at=BASE_TIME),
        factory(hikers[0], trails[2], created_at=BASE_TIME + timedelta(hours=1)),
        factory(hikers[0], trails[1], created_at=BASE_TIME + timedelta(hours=2)),
        factory(hikers[1], trails[0], created_at=BASE_TIME + timedelta(hours=3)),
    ])
    session.flush()

    page = repo_class().list_trails(hikers[0].id)

    assert [t.id for t in page.items] == [trails[1].id, trails[2].id, trails[0].id]
    assert page.total == 3


@LINKS
def test_list_trails_paginates(session, repo_class, model, factory, hikers, trails):
    session.add_all([
        factory(hikers[0], trail, created_at=BASE_TIME + timedelta(hours=i))
        for i, trail in enumerate(trails)
    ])
    session.flush()
    repo = repo_class()

    first = repo.list_trails(hikers[0].id, page=1, per_page=2)
    last = repo.list_trails(hikers[0].id, page=2, per_page=2)

    assert [t.id for t in first.items] == [trails[2].id, trails[1].id]
    assert [t.id for t in last.items] == [trails[0].id]
    assert first.total == last.total == 3


@LINKS
def test_list_trails_without_links_is_empty(repo_class, model, factory, hikers, trails):
    page = repo_class().list_trails(hikers[0].id)

    assert page.items == []
    assert page.total == 0


@LINKS
def test_list_trails_loads_author_and_massif(session, repo_class, model, factory, hikers, trails):
    session.add_all([factory(hikers[0], trail) for trail in trails])
    session.flush()
    user_id = hikers[0].id
    session.expire_all()
    repo = repo_class()

    def load_and_touch():
        for trail in repo.list_trails(user_id).items:
            _ = trail.author.email, trail.massif.name

    # jedan upit za ukupan broj i jedan za stranu
    assert count_queries(load_and_touch) == 2


# --- FavoriteRepository.counts_for_trails ---

def test_counts_for_trails(session, hikers, trails):
    session.add_all([
        make_favorite(hikers[0], trails[0]),
        make_favorite(hikers[1], trails[0]),
        make_favorite(hikers[2], trails[1]),
        make_follow(hikers[0], trails[2]),
    ])
    session.flush()

    counts = FavoriteRepository().counts_for_trails([t.id for t in trails])

    assert counts == {trails[0].id: 2, trails[1].id: 1, trails[2].id: 0}


def test_counts_for_trails_with_empty_list_does_not_query(session):
    result = {}
    assert count_queries(lambda: result.update(FavoriteRepository().counts_for_trails([]))) == 0
    assert result == {}


@pytest.mark.parametrize("count", [2, 20])
def test_counts_for_trails_uses_one_query(session, author, massif, hikers, count):
    trails = [make_trail(author, massif, name=f"Staza {i}") for i in range(count)]
    session.add_all(trails)
    session.flush()
    session.add_all([make_favorite(hikers[i % 3], trail) for i, trail in enumerate(trails)])
    session.flush()
    repo = FavoriteRepository()

    assert count_queries(lambda: repo.counts_for_trails([t.id for t in trails])) == 1


# --- FollowRepository.follower_ids i trails_with_followers ---

def test_follower_ids(session, hikers, trails):
    session.add_all([
        make_follow(hikers[2], trails[0]),
        make_follow(hikers[0], trails[0]),
        make_follow(hikers[1], trails[1]),
        make_favorite(hikers[1], trails[0]),
    ])
    session.flush()
    repo = FollowRepository()

    assert repo.follower_ids(trails[0].id) == [hikers[0].id, hikers[2].id]
    assert repo.follower_ids(trails[1].id) == [hikers[1].id]
    assert repo.follower_ids(trails[2].id) == []


def test_trails_with_followers(session, hikers, trails):
    session.add_all([
        make_follow(hikers[0], trails[2]),
        make_follow(hikers[1], trails[2]),
        make_follow(hikers[0], trails[0]),
        make_favorite(hikers[0], trails[1]),
    ])
    session.flush()

    result = FollowRepository().trails_with_followers()

    # bez ponavljanja staze sa dva pratioca, bez staze koja je samo u omiljenim
    assert [t.id for t in result] == [trails[0].id, trails[2].id]
    assert result[0].peak_lat is not None


def test_trails_with_followers_without_follows_is_empty(trails):
    assert FollowRepository().trails_with_followers() == []
