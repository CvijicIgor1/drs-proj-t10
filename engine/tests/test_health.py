from unittest.mock import Mock

import pytest
import redis
from sqlalchemy.exc import SQLAlchemyError

from app.repositories.health import check_database
from app.services import health as health_service


class FakeRedisClient:
    def __init__(self, ping_result=True, ping_error=None):
        self.ping_result = ping_result
        self.ping_error = ping_error
        self.ping = Mock()
        if ping_error is not None:
            self.ping.side_effect = ping_error
        else:
            self.ping.return_value = ping_result

    def __enter__(self):
        return self

    def __exit__(self, exception_type, exception, traceback):
        return False


@pytest.fixture
def install_redis_client(monkeypatch):
    def install(ping_result=True, ping_error=None):
        client = FakeRedisClient(ping_result=ping_result, ping_error=ping_error)
        factory = Mock(return_value=client)

        def from_url(redis_class, url, **options):
            return factory(url, **options)

        monkeypatch.setattr(
            health_service.redis.Redis,
            "from_url",
            classmethod(from_url),
        )
        return factory, client

    return install


def test_health_returns_ok_when_database_and_redis_are_available(
    web_app,
    monkeypatch,
    install_redis_client,
):
    check_database_mock = Mock()
    monkeypatch.setattr(health_service, "check_database", check_database_mock)
    redis_factory, redis_client = install_redis_client()

    response = web_app.test_client().get("/api/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}
    check_database_mock.assert_called_once_with()
    redis_factory.assert_called_once_with(
        web_app.config["REDIS_URL"],
        socket_connect_timeout=2,
        socket_timeout=2,
    )
    redis_client.ping.assert_called_once_with()


@pytest.mark.parametrize(
    ("database_down", "redis_down", "unavailable"),
    [
        (True, False, {"database": "Nije dostupan."}),
        (False, True, {"redis": "Nije dostupan."}),
        (
            True,
            True,
            {
                "database": "Nije dostupan.",
                "redis": "Nije dostupan.",
            },
        ),
    ],
    ids=["database-down", "redis-down", "both-down"],
)
def test_health_reports_each_unavailable_service(
    web_app,
    monkeypatch,
    install_redis_client,
    database_down,
    redis_down,
    unavailable,
):
    check_database_mock = Mock()
    if database_down:
        check_database_mock.side_effect = SQLAlchemyError("database detail")
    monkeypatch.setattr(health_service, "check_database", check_database_mock)

    redis_error = redis.exceptions.ConnectionError("redis detail") if redis_down else None
    redis_factory, redis_client = install_redis_client(ping_error=redis_error)

    response = web_app.test_client().get("/api/health")

    assert response.status_code == 503
    assert response.get_json() == {
        "error": {
            "code": "service_unavailable",
            "message": "Neki servisi nisu dostupni.",
            "fields": unavailable,
        }
    }
    check_database_mock.assert_called_once_with()
    redis_factory.assert_called_once()
    redis_client.ping.assert_called_once_with()
    assert "database detail" not in response.get_data(as_text=True)
    assert "redis detail" not in response.get_data(as_text=True)


def test_health_treats_false_redis_ping_as_unavailable(
    web_app,
    monkeypatch,
    install_redis_client,
):
    monkeypatch.setattr(health_service, "check_database", Mock())
    _, redis_client = install_redis_client(ping_result=False)

    response = web_app.test_client().get("/api/health")

    assert response.status_code == 503
    assert response.get_json()["error"]["fields"] == {
        "redis": "Nije dostupan."
    }
    redis_client.ping.assert_called_once_with()


def test_database_health_repository_executes_against_postgresql(app):
    with app.app_context():
        check_database()