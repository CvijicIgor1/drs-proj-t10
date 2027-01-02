"""Vremenska prognoza sa keširanjem (#26)."""
import json
from unittest.mock import Mock

import pytest
import requests
from flask_jwt_extended import create_access_token
from redis.exceptions import ConnectionError as RedisConnectionError

from app.services import weather
from app.utils import auth as auth_utils
from tests.factories import make_massif, make_trail, make_user
from tests.test_trails_api import valid_payload

MIDZOR = (43.3958, 22.6767)


def open_meteo_body(days=4, hours=24):
    """Odgovor u obliku koji vraća Open-Meteo za parametre iz #26."""
    return {
        "current": {
            "temperature_2m": -9.2, "wind_speed_10m": 8.7, "precipitation": 0,
            "visibility": 66820, "weather_code": 2,
        },
        "daily": {
            "time": [f"2027-01-{10 + i}" for i in range(days)],
            "weather_code": [3, 77, 71, 0][:days],
            "temperature_2m_max": [-4.0, -5.3, -2.1, 1.5][:days],
            "temperature_2m_min": [-11.0, -7.5, -8.0, -6.2][:days],
            "precipitation_sum": [0, 1.2, 3.4, 0][:days],
            "wind_speed_10m_max": [10.0, 18.8, 25.1, 7.4][:days],
        },
        "hourly": {
            "time": [f"2027-01-10T{h:02d}:00" for h in range(hours)],
            "weather_code": [3] * hours,
            "wind_speed_10m": [12.5] * hours,
            "precipitation": [0.1] * hours,
        },
    }


class FakeRedis:
    def __init__(self):
        self.values, self.ttls = {}, {}

    def get(self, key):
        return self.values.get(key)

    def set(self, key, value, ex=None):
        self.values[key], self.ttls[key] = value, ex

    def delete(self, *keys):
        for key in keys:
            self.values.pop(key, None)
            self.ttls.pop(key, None)


class BrokenRedis:
    def __getattr__(self, name):
        def fail(*args, **kwargs):
            raise RedisConnectionError("Redis nije dostupan")
        return fail


@pytest.fixture
def cache(monkeypatch):
    fake = FakeRedis()
    monkeypatch.setattr(weather, "redis_client", fake)
    return fake


@pytest.fixture
def api_calls(monkeypatch):
    """Zamenjuje poziv Open-Meteo. `response` određuje šta API vraća."""
    class Calls(list):
        response = staticmethod(
            lambda: Mock(status_code=200, json=Mock(return_value=open_meteo_body()))
        )

        def respond(self, factory):
            self.response = factory

    calls = Calls()

    def fake_get(url, params=None, timeout=None):
        calls.append({"url": url, "params": params, "timeout": timeout})
        return calls.response()

    monkeypatch.setattr(weather.requests, "get", fake_get)
    return calls


def _fail_with(error):
    def raise_error():
        raise error
    return raise_error


# --- get_forecast ---

def test_forecast_has_current_conditions_and_next_three_days(app, cache, api_calls):
    with app.app_context():
        forecast = weather.get_forecast(*MIDZOR)

    assert forecast["status"] == "ok"
    assert forecast["current"] == {
        "temperature_c": -9.2, "wind_kmh": 8.7, "precipitation_mm": 0,
        "visibility_m": 66820, "weather_code": 2,
    }
    # Prvi dan iz odgovora je današnji i izostavlja se.
    assert [day["date"] for day in forecast["daily"]] == ["2027-01-11", "2027-01-12", "2027-01-13"]
    assert forecast["daily"][0] == {
        "date": "2027-01-11", "temp_min_c": -7.5, "temp_max_c": -5.3,
        "precipitation_mm": 1.2, "wind_max_kmh": 18.8, "weather_code": 77,
    }
    assert len(forecast["hourly"]) == 24
    assert forecast["hourly"][0] == {
        "time": "2027-01-10T00:00", "weather_code": 3, "wind_kmh": 12.5, "precipitation_mm": 0.1,
    }
    assert forecast["fetched_at"].endswith("Z")


def test_api_gets_exact_coordinates_parameters_and_timeout(app, cache, api_calls):
    with app.app_context():
        weather.get_forecast(43.395812, 22.676749)

    call = api_calls[0]
    assert call["url"] == app.config["WEATHER_API_URL"]
    assert call["params"]["latitude"] == 43.395812
    assert call["params"]["longitude"] == 22.676749
    assert call["params"]["current"] == (
        "temperature_2m,wind_speed_10m,precipitation,visibility,weather_code"
    )
    assert call["params"]["forecast_days"] == 4
    assert call["params"]["forecast_hours"] == 24
    assert call["params"]["timezone"] == "auto"
    assert call["timeout"] == (3, 5)


def test_second_request_within_ttl_does_not_call_api(app, cache, api_calls, caplog, monkeypatch):
    # Alembic u test_migrations.py (fileConfig) gasi loggere koji već postoje.
    monkeypatch.setattr(weather.log, "disabled", False)
    caplog.set_level("INFO", logger="app.services.weather")
    with app.app_context():
        first = weather.get_forecast(*MIDZOR)
        second = weather.get_forecast(*MIDZOR)

    assert len(api_calls) == 1
    assert second == first
    assert "Prognoza iz keša: weather:43.40:22.68" in caplog.text


def test_keys_are_rounded_and_have_ttl(app, cache, api_calls):
    with app.app_context():
        weather.get_forecast(*MIDZOR)

    assert cache.ttls == {"weather:43.40:22.68": 1800, "weather:backup:43.40:22.68": 21600}
    stored = json.loads(cache.values["weather:43.40:22.68"])
    assert "status" not in stored  # status zavisi od toga odakle su podaci
    assert len(stored["daily"]) == 3


def test_coordinates_rounding_to_same_key_share_cache(app, cache, api_calls):
    with app.app_context():
        weather.get_forecast(43.3958, 22.6767)
        weather.get_forecast(43.4012, 22.6801)

    assert len(api_calls) == 1
    assert weather.cache_key(43.3958, 22.6767) == weather.cache_key(43.4012, 22.6801)


@pytest.mark.parametrize("failure", [
    _fail_with(requests.Timeout("timeout")),
    _fail_with(requests.ConnectionError("mreža")),
    lambda: Mock(status_code=503),
    lambda: Mock(status_code=400),
    lambda: Mock(status_code=200, json=Mock(side_effect=ValueError("nije JSON"))),
    lambda: Mock(status_code=200, json=Mock(return_value={"current": {}})),
    lambda: Mock(status_code=200, json=Mock(return_value=open_meteo_body(days=2))),
], ids=["timeout", "mreza", "5xx", "4xx", "nije-json", "nedostaju-polja", "malo-dana"])
def test_failed_call_without_backup_is_unavailable(app, cache, api_calls, failure):
    api_calls.respond(failure)
    with app.app_context():
        forecast = weather.get_forecast(*MIDZOR)

    assert forecast == {
        "status": "unavailable", "fetched_at": None, "current": None, "daily": [], "hourly": [],
    }
    assert cache.values == {}


def test_failed_call_with_backup_is_stale_with_original_time(app, cache, api_calls):
    with app.app_context():
        fresh = weather.get_forecast(*MIDZOR)
        cache.delete(weather.cache_key(*MIDZOR))  # glavni ključ je istekao
        api_calls.respond(_fail_with(requests.Timeout("timeout")))
        stale = weather.get_forecast(*MIDZOR)

    assert stale["status"] == "stale"
    assert stale["fetched_at"] == fresh["fetched_at"]
    assert stale["daily"] == fresh["daily"]


def test_redis_down_still_returns_forecast(app, api_calls, monkeypatch):
    monkeypatch.setattr(weather, "redis_client", BrokenRedis())
    with app.app_context():
        forecast = weather.get_forecast(*MIDZOR)
        weather.invalidate(MIDZOR)  # ni brisanje ne baca grešku

    assert forecast["status"] == "ok"


def test_wrong_api_url_without_backup_is_unavailable(app, cache, monkeypatch):
    """Pravi poziv na adresu na kojoj ništa ne sluša, bez zamene za requests."""
    monkeypatch.setitem(app.config, "WEATHER_API_URL", "http://127.0.0.1:9/v1/forecast")
    with app.app_context():
        assert weather.get_forecast(*MIDZOR)["status"] == "unavailable"


def test_invalidate_deletes_only_main_keys(app, cache, api_calls):
    with app.app_context():
        weather.get_forecast(*MIDZOR)
        weather.invalidate(MIDZOR, (44.0, 19.5))

    assert list(cache.values) == ["weather:backup:43.40:22.68"]


# --- API ---

@pytest.fixture
def trail_setup(session):
    author = make_user(email="autor@test.rs", role="autor")
    hiker = make_user(email="planinar@test.rs")
    massif = make_massif()
    trail = make_trail(author, massif)
    session.add_all([author, hiker, trail])
    session.commit()  # Flask posle zahteva zatvara sesiju
    return {"trail": trail.id, "massif": massif.id, "autor": author.id, "planinar": hiker.id}


@pytest.fixture
def api(app, trail_setup, monkeypatch):
    monkeypatch.setattr(auth_utils, "redis_client", Mock(exists=Mock(return_value=0)))
    client = app.test_client()

    def call(method, url, who="planinar", **kwargs):
        headers = {}
        if who:
            token = create_access_token(identity=str(trail_setup[who]))
            headers["Authorization"] = f"Bearer {token}"
        return client.open(url, method=method, headers=headers, **kwargs)
    return call


def test_weather_endpoint_returns_forecast_without_hourly(api, trail_setup, cache, api_calls):
    response = api("GET", f"/api/trails/{trail_setup['trail']}/weather")

    assert response.status_code == 200
    body = response.get_json()
    assert set(body) == {"status", "fetched_at", "current", "daily"}
    assert body["status"] == "ok"
    assert len(body["daily"]) == 3
    assert api_calls[0]["params"]["latitude"] == 43.3958


def test_weather_endpoint_is_200_when_api_is_down(api, trail_setup, cache, api_calls):
    api_calls.respond(_fail_with(requests.ConnectionError("mreža")))
    response = api("GET", f"/api/trails/{trail_setup['trail']}/weather")

    assert response.status_code == 200
    assert response.get_json() == {
        "status": "unavailable", "fetched_at": None, "current": None, "daily": [],
    }


def test_weather_endpoint_unknown_trail_is_404(api, cache, api_calls):
    assert api("GET", "/api/trails/999999/weather").status_code == 404
    assert api_calls == []


def test_weather_endpoint_requires_login(api, trail_setup, cache, api_calls):
    assert api("GET", f"/api/trails/{trail_setup['trail']}/weather", who=None).status_code == 401


def test_changing_coordinates_shows_forecast_for_new_place(
    api, trail_setup, cache, api_calls, monkeypatch
):
    url = f"/api/trails/{trail_setup['trail']}"
    api("GET", url + "/weather")
    old_key = weather.cache_key(*MIDZOR)
    assert old_key in cache.values

    payload = valid_payload(trail_setup["massif"], peak_lat=44.2, peak_lon=20.1)
    assert api("PUT", url, who="autor", json=payload).status_code == 200
    assert old_key not in cache.values

    api("GET", url + "/weather")
    assert api_calls[-1]["params"]["latitude"] == 44.2
    assert "weather:44.20:20.10" in cache.values


def test_update_without_coordinate_change_keeps_cache(api, trail_setup, cache, api_calls):
    url = f"/api/trails/{trail_setup['trail']}"
    api("GET", url + "/weather")

    payload = valid_payload(trail_setup["massif"], name="Novi naziv")
    assert api("PUT", url, who="autor", json=payload).status_code == 200
    assert weather.cache_key(*MIDZOR) in cache.values
