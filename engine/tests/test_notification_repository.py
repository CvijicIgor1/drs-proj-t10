"""NotificationRepository (#42)."""
from datetime import UTC, datetime, timedelta

import pytest

from app.models import Notification
from app.repositories.notification_repository import NotificationRepository
from tests.factories import make_massif, make_notification, make_trail, make_user
from tests.query_count import count_queries

BASE_TIME = datetime(2026, 6, 1, 8, 0, tzinfo=UTC)


@pytest.fixture
def repo(session):
    return NotificationRepository()


@pytest.fixture
def users(session):
    found = [make_user() for _ in range(3)]
    session.add_all(found)
    session.flush()
    return found


@pytest.fixture
def trail(session):
    trail = make_trail(make_user(role="autor"), make_massif(), name="Midžor")
    session.add(trail)
    session.flush()
    return trail


def _notify(session, user, hours=0, **overrides):
    notification = make_notification(user, created_at=BASE_TIME + timedelta(hours=hours), **overrides)
    session.add(notification)
    session.flush()
    return notification


# --- create_many ---

def test_create_many_in_one_query(session, repo, users, trail):
    ids = [user.id for user in users]

    def create():
        created = repo.create_many(ids, "novi_prelazak", "Novi prelazak na stazi Midžor.", trail.id)
        assert [n.user_id for n in created] == ids
        assert all(n.id is not None and n.is_read is False for n in created)

    assert count_queries(create) == 1
    assert repo.count() == 3
    stored = session.query(Notification).all()
    assert {(n.type, n.message, n.trail_id) for n in stored} == {
        ("novi_prelazak", "Novi prelazak na stazi Midžor.", trail.id),
    }


def test_create_many_with_empty_list_does_nothing(repo):
    assert count_queries(lambda: repo.create_many([], "nevreme", "Nevreme.")) == 0
    assert repo.count() == 0


def test_create_many_without_trail_and_duplicates(repo, users):
    created = repo.create_many([users[0].id, users[0].id, users[1].id], "nevreme", "Nevreme na Midžoru.")

    assert [n.user_id for n in created] == [users[0].id, users[1].id]
    assert all(n.trail_id is None for n in created)


# --- lista i broj nepročitanih ---

def test_list_for_user_newest_first_with_pagination(session, repo, users):
    old = _notify(session, users[0], hours=1)
    new = _notify(session, users[0], hours=5)
    middle = _notify(session, users[0], hours=3)
    _notify(session, users[1], hours=9)

    page = repo.list_for_user(users[0].id, page=1, per_page=2)
    assert [n.id for n in page.items] == [new.id, middle.id]
    assert page.total == 3
    assert [n.id for n in repo.list_for_user(users[0].id, page=2, per_page=2).items] == [old.id]


def test_unread_count_only_own_unread(session, repo, users):
    _notify(session, users[0])
    _notify(session, users[0])
    _notify(session, users[0], is_read=True)
    _notify(session, users[1])

    assert repo.unread_count(users[0].id) == 2
    assert repo.unread_count(users[2].id) == 0


# --- get_for_user ---

def test_get_for_user_returns_own_notification(session, repo, users):
    notification = _notify(session, users[0])

    assert repo.get_for_user(notification.id, users[0].id) is notification


def test_get_for_user_hides_other_users_notification(session, repo, users):
    notification = _notify(session, users[0])

    assert repo.get_for_user(notification.id, users[1].id) is None
    assert repo.get_for_user(999999, users[0].id) is None


# --- mark_all_read ---

def test_mark_all_read_changes_only_own_unread(session, repo, users):
    mine = [_notify(session, users[0]), _notify(session, users[0])]
    _notify(session, users[0], is_read=True)
    other = _notify(session, users[1])

    assert repo.mark_all_read(users[0].id) == 2
    assert all(n.is_read for n in mine)  # i objekti u sesiji su osveženi
    assert repo.unread_count(users[0].id) == 0
    session.refresh(other)
    assert other.is_read is False


def test_mark_all_read_without_unread_returns_zero(repo, users):
    assert repo.mark_all_read(users[0].id) == 0
