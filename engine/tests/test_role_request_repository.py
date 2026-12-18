from datetime import UTC, datetime

import pytest
from sqlalchemy.exc import IntegrityError

from app.models.users import Role, RoleRequestStatus
from app.repositories.role_requests import RoleRequestRepository
from app.repositories.users import UserRepository
from tests.factories import make_role_request, make_user


@pytest.fixture
def repo(session):
    return RoleRequestRepository()


@pytest.fixture
def user(session):
    return UserRepository().add(make_user())


def test_get_pending_for_user(session, repo, user):
    request = repo.add(make_role_request(user))
    assert repo.get_pending_for_user(user.id) is request
    request.status = RoleRequestStatus.ODBIJEN
    session.flush()
    assert repo.get_pending_for_user(user.id) is None


def test_second_pending_request_is_rejected_but_allowed_after_rejection(session, repo, user):
    first = repo.add(make_role_request(user))
    with pytest.raises(IntegrityError):
        with session.begin_nested():
            repo.add(make_role_request(user))
    first.status = RoleRequestStatus.ODBIJEN
    session.flush()
    repo.add(make_role_request(user))


def test_list_for_user_returns_newest_first(repo, user):
    old = repo.add(make_role_request(user, status=RoleRequestStatus.ODBIJEN))
    new = repo.add(make_role_request(user))
    assert repo.list_for_user(user.id) == [new, old]


def test_list_by_status_paginates(repo):
    for _ in range(3):
        repo.add(make_role_request(UserRepository().add(make_user())))
    page = repo.list_by_status(RoleRequestStatus.NA_CEKANJU, page=1, per_page=2)
    assert page.total == 3
    assert len(page.items) == 2


def test_get_for_update(repo, user):
    request = repo.add(make_role_request(user))
    assert repo.get_for_update(request.id) is request
    assert repo.get_for_update(999999) is None


def test_deleting_admin_keeps_decided_requests(session, repo, user):
    users = UserRepository()
    admin = users.add(make_user(role=Role.ADMINISTRATOR))
    request = repo.add(make_role_request(
        user,
        status=RoleRequestStatus.ODOBREN,
        decided_by=admin.id,
        decided_at=datetime.now(UTC),
    ))
    users.delete(admin)
    session.refresh(request)
    assert request.decided_by is None
    assert repo.get(request.id) is not None