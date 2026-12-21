import pytest
from flask_jwt_extended import current_user  # noqa: F401
from werkzeug.exceptions import Forbidden

from app.cli import create_admin
from app.models.users import Role
from app.repositories.users import UserRepository
from app.services import auth_service
from app.utils import auth as auth_utils
from app.utils.auth import roles_required
from app.utils.db import transaction

PAYLOAD = {
    "first_name": "Ana",
    "last_name": "Anić",
    "email": "ana@example.com",
    "birth_date": "1995-05-17",
    "gender": "zenski",
    "country": "Srbija",
    "street": "Bulevar",
    "street_number": "12a",
    "password": "Lozinka123",
}


class FakeRedis:
    def __init__(self):
        self.values = {}
        self.ttls = {}

    def get(self, key):
        return self.values.get(key)

    def set(self, key, value, ex=None):
        self.values[key] = str(value)
        self.ttls[key] = ex

    def incr(self, key):
        self.values[key] = str(int(self.values.get(key, 0)) + 1)
        return int(self.values[key])

    def expire(self, key, seconds):
        self.ttls[key] = seconds

    def exists(self, key):
        return int(key in self.values)

    def ttl(self, key):
        return self.ttls.get(key, -1) if key in self.values else -2

    def delete(self, *keys):
        for key in keys:
            self.values.pop(key, None)
            self.ttls.pop(key, None)


@pytest.fixture
def fake_redis(monkeypatch):
    fake = FakeRedis()
    monkeypatch.setattr(auth_service, "redis_client", fake)
    monkeypatch.setattr(auth_utils, "redis_client", fake)
    return fake


@pytest.fixture
def client(app, session, fake_redis):
    return app.test_client()


def register(client, **overrides):
    return client.post("/api/auth/register", json={**PAYLOAD, **overrides})


def login(client, email="ana@example.com", password="Lozinka123"):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def auth_header(client):
    token = login(client).get_json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_register_creates_planinar_without_password(client):
    response = register(client, email="  Ana@Example.COM ")

    assert response.status_code == 201
    body = response.get_json()
    assert body["email"] == "ana@example.com"
    assert body["role"] == "planinar"
    assert "password" not in body
    assert "password_hash" not in body


def test_register_ignores_role_field(client):
    response = register(client, role="administrator")

    assert response.status_code == 201
    assert response.get_json()["role"] == "planinar"


def test_register_duplicate_email_returns_409(client):
    assert register(client).status_code == 201
    response = register(client, email="ANA@example.com")

    assert response.status_code == 409
    assert "email" in response.get_json()["error"]["fields"]


@pytest.mark.parametrize(
    "overrides",
    [
        {"password": "Ab1"},
        {"password": "š" * 37},  # 37 karaktera, ali 74 bajta
        {"email": "nije-imejl"},
        {"gender": "nepoznato"},
        {"birth_date": "2999-01-01"},
        {"first_name": "   "},
    ],
    ids=["kratka", "preko-72-bajta", "imejl", "pol", "datum", "prazno-ime"],
)
def test_register_validation_returns_422(client, overrides):
    response = register(client, **overrides)

    assert response.status_code == 422
    assert response.get_json()["error"]["code"] == "validation_error"


def test_login_returns_token_and_user(client):
    register(client)
    response = login(client)

    assert response.status_code == 200
    body = response.get_json()
    assert body["access_token"]
    assert body["user"]["email"] == "ana@example.com"


def test_wrong_password_and_unknown_email_look_the_same(client):
    register(client)

    wrong_password = login(client, password="PogresnaLozinka1")
    unknown_email = login(client, email="niko@example.com")

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.get_json() == unknown_email.get_json()


def test_three_failures_block_even_correct_password(client):
    register(client)

    assert login(client, password="Pogresna1").status_code == 401
    assert login(client, password="Pogresna1").status_code == 401
    third = login(client, password="Pogresna1")
    assert third.status_code == 429
    assert third.get_json()["error"]["retry_after"] > 0

    blocked = login(client)  # ispravna lozinka
    assert blocked.status_code == 429
    assert blocked.get_json()["error"]["retry_after"] > 0


def test_block_lasts_one_minute_by_default(client):
    register(client)

    for _ in range(3):
        response = login(client, password="Pogresna1")

    assert response.status_code == 429
    assert response.get_json()["error"]["retry_after"] == 60
    assert response.headers["Retry-After"] == "60"


def test_block_duration_comes_from_config(client, monkeypatch):
    monkeypatch.setitem(client.application.config, "LOGIN_BLOCK_SECONDS", 5 * 60)
    register(client)

    for _ in range(3):
        response = login(client, password="Pogresna1")

    assert response.get_json()["error"]["retry_after"] == 300


def test_after_block_user_has_three_attempts_again(client, fake_redis):
    register(client)
    for _ in range(3):
        login(client, password="Pogresna1")
    # Blokada je istekla.
    fake_redis.delete("login:block:ana@example.com")

    assert login(client, password="Pogresna1").status_code == 401
    assert login(client).status_code == 200


def test_successful_login_resets_counter(client):
    register(client)

    login(client, password="Pogresna1")
    login(client, password="Pogresna1")
    assert login(client).status_code == 200

    assert login(client, password="Pogresna1").status_code == 401
    assert login(client, password="Pogresna1").status_code == 401


def test_over_72_bytes_password_on_login_is_just_a_failure(client):
    register(client)

    assert login(client, password="š" * 40).status_code == 401


def test_me_requires_token(client):
    response = client.get("/api/users/me")

    assert response.status_code == 401
    assert response.get_json() == {
        "error": {"code": "unauthorized", "message": "Niste prijavljeni.", "fields": {}}
    }


def test_me_returns_current_user(client):
    register(client)
    response = client.get("/api/users/me", headers=auth_header(client))

    assert response.status_code == 200
    assert response.get_json()["email"] == "ana@example.com"


def test_logout_blacklists_token(client, fake_redis):
    register(client)
    headers = auth_header(client)

    assert client.get("/api/users/me", headers=headers).status_code == 200
    assert client.post("/api/auth/logout", headers=headers).status_code == 204
    assert any(key.startswith("jwt:blacklist:") for key in fake_redis.values)
    assert client.get("/api/users/me", headers=headers).status_code == 401


def test_token_of_deleted_user_stops_working(client):
    register(client)
    headers = auth_header(client)

    user = UserRepository().get_by_email("ana@example.com")
    with transaction():
        UserRepository().delete(user)

    assert client.get("/api/users/me", headers=headers).status_code == 401


def test_roles_required_reads_role_from_database(client, app):
    register(client)
    headers = auth_header(client)

    @roles_required("autor")
    def protected():
        return "ok"

    with app.test_request_context(headers=headers):
        with pytest.raises(Forbidden):
            protected()

    user = UserRepository().get_by_email("ana@example.com")
    with transaction():
        user.role = Role.AUTOR

    with app.test_request_context(headers=headers):
        assert protected() == "ok"


def test_create_admin_command(app, session):
    runner = app.test_cli_runner()
    result = runner.invoke(
        create_admin, ["--email", "Admin@Example.com", "--password", "Lozinka123"]
    )

    assert result.exit_code == 0
    admin = UserRepository().get_by_email("admin@example.com")
    assert admin.role is Role.ADMINISTRATOR
    assert admin.check_password("Lozinka123")