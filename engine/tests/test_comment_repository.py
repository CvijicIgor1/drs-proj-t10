"""CommentRepository (#41)."""
from datetime import UTC, datetime, timedelta

import pytest

from app.repositories.comment_repository import CommentRepository
from tests.factories import make_comment, make_massif, make_trail, make_user
from tests.query_count import count_queries

BASE_TIME = datetime(2026, 6, 1, 8, 0, tzinfo=UTC)


@pytest.fixture
def repo(session):
    return CommentRepository()


@pytest.fixture
def hikers(session):
    users = [make_user() for _ in range(2)]
    session.add_all(users)
    session.flush()
    return users


@pytest.fixture
def trails(session):
    author = make_user(role="autor")
    massif = make_massif()
    trails = [make_trail(author, massif, name=f"Staza {i}") for i in range(2)]
    session.add_all(trails)
    session.flush()
    return trails


def _comment(user, trail, hours, title=None):
    return make_comment(
        user, trail, title=title or f"Komentar {hours}", created_at=BASE_TIME + timedelta(hours=hours)
    )


def test_add_get_and_delete_comment(session, repo, hikers, trails):
    comment = repo.add(make_comment(hikers[0], trails[0]))

    assert repo.get(comment.id) is comment

    repo.delete(comment)
    assert repo.get(comment.id) is None


def test_list_for_trail_returns_newest_first(session, repo, hikers, trails):
    session.add_all([
        _comment(hikers[0], trails[0], 0, "Prvi"),
        _comment(hikers[1], trails[0], 2, "Treći"),
        _comment(hikers[0], trails[0], 1, "Drugi"),
        _comment(hikers[0], trails[1], 3, "Druga staza"),
    ])
    session.flush()

    page = repo.list_for_trail(trails[0].id)

    assert [c.title for c in page.items] == ["Treći", "Drugi", "Prvi"]
    assert page.total == 3


def test_list_for_trail_with_equal_times_is_stable(session, repo, hikers, trails):
    comments = [_comment(hikers[0], trails[0], 0, f"K{i}") for i in range(3)]
    session.add_all(comments)
    session.flush()

    page = repo.list_for_trail(trails[0].id)

    # isto vreme: noviji id prvi, da se komentari ne ponavljaju između strana
    assert [c.id for c in page.items] == sorted((c.id for c in comments), reverse=True)


def test_list_for_trail_paginates(session, repo, hikers, trails):
    session.add_all([_comment(hikers[0], trails[0], i) for i in range(3)])
    session.flush()

    first = repo.list_for_trail(trails[0].id, page=1, per_page=2)
    last = repo.list_for_trail(trails[0].id, page=2, per_page=2)

    assert [c.title for c in first.items] == ["Komentar 2", "Komentar 1"]
    assert [c.title for c in last.items] == ["Komentar 0"]
    assert first.total == last.total == 3


def test_list_for_trail_without_comments_is_empty(repo, trails):
    page = repo.list_for_trail(trails[0].id)

    assert page.items == []
    assert page.total == 0


def test_list_for_trail_loads_user(session, repo, hikers, trails):
    session.add_all([_comment(hikers[i % 2], trails[0], i) for i in range(4)])
    session.flush()
    trail_id = trails[0].id
    session.expire_all()

    def load_and_touch():
        for comment in repo.list_for_trail(trail_id).items:
            _ = comment.user.first_name

    # jedan upit za ukupan broj i jedan za stranu, sa korisnikom
    assert count_queries(load_and_touch) == 2


def test_image_public_ids_only_for_given_trail(session, repo, hikers, trails):
    session.add_all([
        make_comment(hikers[0], trails[0], image_public_id="comments/1"),
        make_comment(hikers[1], trails[0]),
        make_comment(hikers[0], trails[1], image_public_id="comments/2"),
    ])
    session.flush()

    assert repo.image_public_ids(trails[0].id) == ["comments/1"]
