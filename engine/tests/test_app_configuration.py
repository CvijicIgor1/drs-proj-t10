import app as app_package
import pytest
from flask import jsonify


BASE_OVERRIDES = {
    "SECRET_KEY": "configuration-test-secret",
    "JWT_SECRET_KEY": "configuration-test-jwt-secret",
    "TESTING": True,
    "SQLALCHEMY_DATABASE_URI": (
        "postgresql+psycopg2://test:test@localhost/configuration_tests_test"
    ),
    "CLIENT_URL": "http://localhost:5173, https://example.test",
    "REDIS_URL": "redis://localhost:6379/0",
}


@pytest.mark.parametrize("secret_name", ["SECRET_KEY", "JWT_SECRET_KEY"])
@pytest.mark.parametrize("secret_value", [None, "", "   "])
def test_create_app_rejects_missing_or_blank_secrets(secret_name, secret_value):
    overrides = {**BASE_OVERRIDES, secret_name: secret_value}

    with pytest.raises(RuntimeError, match=f"{secret_name} nije podešen"):
        app_package.create_app(overrides)


@pytest.mark.parametrize("client_url", ["", "   ", "*", "http://localhost:5173, *"])
def test_create_app_rejects_empty_or_wildcard_client_origins(client_url):
    overrides = {**BASE_OVERRIDES, "CLIENT_URL": client_url}

    with pytest.raises(RuntimeError, match="CLIENT_URL mora sadržati"):
        app_package.create_app(overrides)


def test_cors_allows_configured_origins_and_rejects_others(web_app):
    @web_app.get("/__test__/cors")
    def cors_probe():
        return jsonify(status="ok")

    client = web_app.test_client()
    allowed_origins = ("http://localhost:5173", "https://example.test")

    for origin in allowed_origins:
        response = client.get("/__test__/cors", headers={"Origin": origin})
        assert response.headers["Access-Control-Allow-Origin"] == origin

    denied = client.get(
        "/__test__/cors",
        headers={"Origin": "https://not-allowed.test"},
    )
    assert "Access-Control-Allow-Origin" not in denied.headers


def test_socketio_receives_same_parsed_cors_origins(monkeypatch):
    calls = []

    def record_init_app(application, **kwargs):
        calls.append(kwargs)

    monkeypatch.setattr(app_package.socketio, "init_app", record_init_app)
    app_package.create_app(BASE_OVERRIDES)

    assert len(calls) == 1
    assert calls[0]["cors_allowed_origins"] == [
        "http://localhost:5173",
        "https://example.test",
    ]
    assert calls[0]["message_queue"] == BASE_OVERRIDES["REDIS_URL"]