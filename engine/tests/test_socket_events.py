from datetime import timedelta
from types import SimpleNamespace

import pytest
from flask_jwt_extended import create_access_token, decode_token
from flask_socketio import SocketIO

from app import create_app
from app.models import Role
from app.sockets import events


class FakeRedis:
    def __init__(self):
        self.revoked = set()

    def exists(self, key):
        return int(key in self.revoked)


@pytest.fixture
def socket_setup(monkeypatch):
    app = create_app({
        "SECRET_KEY": "socket-test-secret",
        "JWT_SECRET_KEY": "socket-test-jwt-secret-long-enough",
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": (
            "postgresql+psycopg2://test:test@localhost/socket_tests_test"
        ),
        "CLIENT_URL": "http://localhost:5173",
        "REDIS_URL": None,
    })
    test_socketio = SocketIO(async_mode="threading")
    test_socketio.init_app(app, message_queue=None)
    events.register_events(test_socketio)
    monkeypatch.setattr(events, "socketio", test_socketio)

    users = {
        1: SimpleNamespace(id=1, role=Role.PLANINAR),
        2: SimpleNamespace(id=2, role=Role.PLANINAR),
        3: SimpleNamespace(id=3, role=Role.ADMINISTRATOR),
    }
    redis = FakeRedis()
    monkeypatch.setattr(events, "redis_client", redis)
    monkeypatch.setattr(
        events.UserRepository,
        "get",
        lambda _repository, user_id: users.get(user_id),
    )
    return app, users, redis, test_socketio


def _token(app, user_id, expires_delta=None):
    with app.app_context():
        return create_access_token(
            identity=str(user_id),
            expires_delta=expires_delta,
        )


@pytest.mark.parametrize(
    "token_kind",
    ["missing", "malformed", "expired", "revoked", "deleted-user"],
)
def test_socket_connection_rejects_invalid_or_revoked_token(
    socket_setup, token_kind
):
    app, _users, redis, test_socketio = socket_setup
    auth = None

    if token_kind == "malformed":
        auth = {"token": "not-a-jwt"}
    elif token_kind == "expired":
        auth = {"token": _token(app, 1, timedelta(seconds=-1))}
    elif token_kind == "revoked":
        token = _token(app, 1)
        with app.app_context():
            redis.revoked.add(f"jwt:blacklist:{decode_token(token)['jti']}")
        auth = {"token": token}
    elif token_kind == "deleted-user":
        auth = {"token": _token(app, 99)}

    socket_client = test_socketio.test_client(app, auth=auth)
    assert not socket_client.is_connected()


def test_socket_events_are_sent_only_to_user_and_admin_rooms(socket_setup):
    app, _users, _redis, test_socketio = socket_setup

    user_one = test_socketio.test_client(
        app, auth={"token": _token(app, 1)}
    )
    user_two = test_socketio.test_client(
        app, auth={"token": _token(app, 2)}
    )
    admin = test_socketio.test_client(
        app, auth={"token": _token(app, 3)}
    )

    assert user_one.is_connected()
    assert user_two.is_connected()
    assert admin.is_connected()

    events.notify_user(1, "private:test", {"user_id": 1})
    assert user_one.get_received() == [
        {"name": "private:test", "args": [{"user_id": 1}], "namespace": "/"}
    ]
    assert user_two.get_received() == []
    assert admin.get_received() == []

    events.notify_admins("admin:test", {"ok": True})
    assert admin.get_received() == [
        {"name": "admin:test", "args": [{"ok": True}], "namespace": "/"}
    ]
    assert user_one.get_received() == []
    assert user_two.get_received() == []
