from unittest.mock import Mock

import pytest

from app.models.users import Role, RoleRequestStatus
from app.repositories.massif_repository import MassifRepository
from app.repositories.role_requests import RoleRequestRepository
from app.repositories.trail_repository import TrailRepository
from app.repositories.users import UserRepository
from app.services import auth_service, role_request_service, storage
from app.utils import auth as auth_utils
from tests.factories import make_massif, make_role_request, make_trail, make_user


class FakeRedis:
    def __init__(self):
        self.values = {}
        self.ttls = {}

    def exists(self, key):
        return int(key in self.values)

    def ttl(self, key):
        return self.ttls.get(key, -2)

    def incr(self, key):
        self.values[key] = int(self.values.get(key, 0)) + 1
        return self.values[key]

    def expire(self, key, seconds):
        self.ttls[key] = seconds

    def delete(self, *keys):
        for key in keys:
            self.values.pop(key, None)
            self.ttls.pop(key, None)


@pytest.fixture(autouse=True)
def fake_auth_redis(monkeypatch):
    redis = FakeRedis()
    monkeypatch.setattr(auth_utils, "redis_client", redis)
    monkeypatch.setattr(auth_service, "redis_client", redis)
    return redis


def _headers(app, user):
    with app.test_client() as client:
        response = client.post(
            "/api/auth/login",
            json={"email": user.email, "password": "Lozinka123"},
        )
    assert response.status_code == 200, response.get_json()
    return {"Authorization": f"Bearer {response.get_json()['access_token']}"}


def _new_user(role, **overrides):
    return UserRepository().add(make_user(role=role, **overrides))


def test_planinar_can_submit_one_pending_request_and_admin_gets_event(
    app, session, monkeypatch
):
    redis = FakeRedis()
    monkeypatch.setattr(auth_utils, "redis_client", redis)
    planinar = _new_user(Role.PLANINAR)
    client = app.test_client()
    notify_admins = Mock()
    monkeypatch.setattr(role_request_service, "notify_admins", notify_admins)

    created = client.post("/api/role-requests", headers=_headers(app, planinar))

    assert created.status_code == 201, created.get_json()
    assert created.get_json()["status"] == RoleRequestStatus.NA_CEKANJU.value
    notify_admins.assert_called_once()
    assert notify_admins.call_args.args[0] == "role_request:new"

    duplicate = client.post("/api/role-requests", headers=_headers(app, planinar))
    assert duplicate.status_code == 409
    own_requests = client.get("/api/role-requests/me", headers=_headers(app, planinar))
    assert len(own_requests.get_json()["items"]) == 1


def test_approval_updates_role_and_sends_email_and_socket_event(
    app, session, monkeypatch
):
    monkeypatch.setattr(auth_utils, "redis_client", FakeRedis())
    planinar = _new_user(Role.PLANINAR)
    admin = _new_user(Role.ADMINISTRATOR)
    role_request = RoleRequestRepository().add(make_role_request(planinar))
    enqueue_email = Mock()
    notify_user = Mock()
    monkeypatch.setattr(role_request_service, "enqueue_email", enqueue_email)
    monkeypatch.setattr(role_request_service, "notify_user", notify_user)
    client = app.test_client()

    response = client.post(
        f"/api/admin/role-requests/{role_request.id}/approve",
        headers=_headers(app, admin),
    )

    assert response.status_code == 200
    assert response.get_json()["status"] == RoleRequestStatus.ODOBREN.value
    assert client.get("/api/users/me", headers=_headers(app, planinar)).get_json()["role"] == "autor"
    enqueue_email.assert_called_once_with(
        planinar.email,
        "Zahtev za ulogu autora je odobren",
        "role_request_approved",
        first_name=planinar.first_name,
    )
    notify_user.assert_called_once_with(
        planinar.id,
        "role_request:decided",
        {"id": role_request.id, "status": "odobren", "reason": None},
    )

    repeated = client.post(
        f"/api/admin/role-requests/{role_request.id}/approve",
        headers=_headers(app, admin),
    )
    assert repeated.status_code == 409
    assert enqueue_email.call_count == 1


def test_rejection_requires_reason_and_includes_it_in_email(
    app, session, monkeypatch
):
    monkeypatch.setattr(auth_utils, "redis_client", FakeRedis())
    monkeypatch.setattr(role_request_service, "notify_admins", Mock())
    planinar = _new_user(Role.PLANINAR)
    admin = _new_user(Role.ADMINISTRATOR)
    role_request = RoleRequestRepository().add(make_role_request(planinar))
    enqueue_email = Mock()
    monkeypatch.setattr(role_request_service, "enqueue_email", enqueue_email)
    client = app.test_client()
    headers = _headers(app, admin)
    url = f"/api/admin/role-requests/{role_request.id}/reject"

    assert client.post(url, headers=headers, json={}).status_code == 422
    assert client.post(url, headers=headers, json={"reason": "   "}).status_code == 422

    response = client.post(url, headers=headers, json={"reason": "  Navedite više uspona.  "})
    assert response.status_code == 200
    assert response.get_json()["rejection_reason"] == "Navedite više uspona."
    enqueue_email.assert_called_once_with(
        planinar.email,
        "Zahtev za ulogu autora je odbijen",
        "role_request_rejected",
        first_name=planinar.first_name,
        reason="Navedite više uspona.",
    )
    new_request = client.post(
        "/api/role-requests", headers=_headers(app, planinar)
    )
    assert new_request.status_code == 201


def test_admin_lists_users_and_role_requests_with_filters(app, session, monkeypatch):
    monkeypatch.setattr(auth_utils, "redis_client", FakeRedis())
    planinar = _new_user(Role.PLANINAR)
    author = _new_user(Role.AUTOR)
    admin = _new_user(Role.ADMINISTRATOR)
    RoleRequestRepository().add(make_role_request(planinar))
    client = app.test_client()
    headers = _headers(app, admin)

    users = client.get("/api/admin/users?role=planinar&page=1", headers=headers)
    assert users.status_code == 200
    assert users.get_json()["total"] == 1
    assert users.get_json()["items"][0]["id"] == planinar.id

    requests = client.get(
        "/api/admin/role-requests?status=na_cekanju", headers=headers
    )
    assert requests.status_code == 200
    assert requests.get_json()["total"] == 1
    assert requests.get_json()["items"][0]["user_id"] == planinar.id
    assert author.id != planinar.id


def test_non_admin_users_get_forbidden_on_admin_routes(app, session, monkeypatch):
    monkeypatch.setattr(auth_utils, "redis_client", FakeRedis())
    planinar = _new_user(Role.PLANINAR)
    author = _new_user(Role.AUTOR)
    client = app.test_client()
    urls = [
        ("get", "/api/admin/role-requests"),
        ("post", "/api/admin/role-requests/1/approve"),
        ("post", "/api/admin/role-requests/1/reject"),
        ("get", "/api/admin/users"),
        ("delete", f"/api/admin/users/{author.id}"),
    ]

    for user in (planinar, author):
        headers = _headers(app, user)
        for method, url in urls:
            request_method = getattr(client, method)
            response = (
                request_method(url, headers=headers, json={})
                if method == "post"
                else request_method(url, headers=headers)
            )
            assert response.status_code == 403, (user.role, method, url)


def test_admin_cannot_delete_self_and_deleted_user_loses_access(
    app, session, monkeypatch
):
    redis = FakeRedis()
    monkeypatch.setattr(auth_utils, "redis_client", redis)
    monkeypatch.setattr(auth_service, "redis_client", redis)
    admin = _new_user(Role.ADMINISTRATOR)
    target = _new_user(Role.PLANINAR, password="Lozinka123")
    target.image_public_id = "avatars/target"
    massif = MassifRepository().add(make_massif())
    trail = make_trail(target, massif, image_public_id="trails/target")
    TrailRepository().add(trail)
    enqueue_deletions = Mock()
    monkeypatch.setattr(storage, "enqueue_image_deletions", enqueue_deletions)
    client = app.test_client()
    admin_headers = _headers(app, admin)
    target_headers = _headers(app, target)
    target_email = target.email

    own_delete = client.delete(f"/api/admin/users/{admin.id}", headers=admin_headers)
    assert own_delete.status_code == 409

    deleted = client.delete(f"/api/admin/users/{target.id}", headers=admin_headers)
    assert deleted.status_code == 204
    enqueue_deletions.assert_called_once_with(["avatars/target", "trails/target"])
    assert client.get("/api/users/me", headers=target_headers).status_code == 401
    assert client.post(
        "/api/auth/login",
        json={"email": target_email, "password": "Lozinka123"},
    ).status_code == 401

