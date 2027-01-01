"""Vremenska prognoza za najvišu tačku staze (#26).

Svi pozivi ka Open-Meteo idu kroz `get_forecast(lat, lon)`, i iz Engine-a i iz
worker-a (#29). Odgovor se kešira u Redis-u: glavni ključ kratko (30 min), a
rezervna kopija duže (6 h), da bi stranica staze imala podatke i kada API
nije dostupan. Funkcija nikada ne baca grešku zbog API-ja ili Redis-a.
"""
import json
import logging
from datetime import datetime, timezone

import requests
from flask import current_app
from redis.exceptions import RedisError

from ..extensions import redis_client

log = logging.getLogger(__name__)

OK = "ok"
STALE = "stale"
UNAVAILABLE = "unavailable"

FORECAST_DAYS = 3

_PARAMS = {
    "current": "temperature_2m,wind_speed_10m,precipitation,visibility,weather_code",
    "daily": (
        "weather_code,temperature_2m_max,temperature_2m_min,"
        "precipitation_sum,wind_speed_10m_max"
    ),
    "hourly": "weather_code,wind_speed_10m,precipitation",
    # daily počinje od danas, pa je potreban dan više za „naredna tri dana“
    "forecast_days": FORECAST_DAYS + 1,
    "forecast_hours": 24,
    "timezone": "auto",
}


class WeatherApiError(Exception):
    """Open-Meteo nije odgovorio ili je odgovor neispravan."""


def cache_key(lat, lon):
    # Zaokružuje se samo ključ, a API-ju idu tačne koordinate (#26, tačka 3).
    return f"weather:{float(lat):.2f}:{float(lon):.2f}"


def backup_key(lat, lon):
    return f"weather:backup:{float(lat):.2f}:{float(lon):.2f}"


def get_forecast(lat, lon):
    """Uslovi na vrhu i prognoza za tri dana, uvek kao rečnik sa `status`.

    `status` je `ok` (sveži podaci ili keš), `stale` (rezervna kopija) ili
    `unavailable` (nema podataka). `fetched_at` je vreme preuzimanja sa API-ja.
    """
    key = cache_key(lat, lon)
    cached = _read(key)
    if cached is not None:
        log.info("Prognoza iz keša: %s", key)
        return {**cached, "status": OK}

    try:
        forecast = fetch_forecast(lat, lon)
    except WeatherApiError as error:
        log.warning("Open-Meteo nije dostupan (%s): %s", key, error)
        backup = _read(backup_key(lat, lon))
        if backup is not None:
            return {**backup, "status": STALE}
        return {"status": UNAVAILABLE, "fetched_at": None, "current": None, "daily": [], "hourly": []}

    _write(key, forecast, current_app.config["WEATHER_CACHE_SECONDS"])
    _write(backup_key(lat, lon), forecast, current_app.config["WEATHER_BACKUP_SECONDS"])
    return {**forecast, "status": OK}


def fetch_forecast(lat, lon):
    """Jedan poziv Open-Meteo, bez keša. Baca `WeatherApiError` pri svakom neuspehu."""
    config = current_app.config
    log.info("Poziv Open-Meteo za %s, %s", lat, lon)
    try:
        response = requests.get(
            config["WEATHER_API_URL"],
            params={"latitude": float(lat), "longitude": float(lon), **_PARAMS},
            timeout=(config["WEATHER_CONNECT_TIMEOUT"], config["WEATHER_READ_TIMEOUT"]),
        )
    except requests.RequestException as error:  # timeout i greška mreže
        raise WeatherApiError(str(error)) from error

    if response.status_code >= 500:
        raise WeatherApiError(f"status {response.status_code}")
    if response.status_code != 200:
        raise WeatherApiError(f"neočekivan status {response.status_code}")

    try:
        return _parse(response.json())
    except (ValueError, KeyError, TypeError, IndexError) as error:
        raise WeatherApiError(f"neispravan odgovor: {error}") from error


def invalidate(*coordinates):
    """Briše keš za date parove (lat, lon), npr. posle izmene koordinata staze.

    Rezervna kopija ostaje, jer i dalje tačno opisuje to mesto.
    """
    keys = {cache_key(lat, lon) for lat, lon in coordinates}
    try:
        redis_client.delete(*keys)
    except RedisError as error:
        log.warning("Brisanje keša prognoze nije uspelo: %s", error)


# --- pomoćne ---

def _parse(body):
    current = body["current"]
    daily = body["daily"]
    hourly = body["hourly"]

    days = [
        {
            "date": daily["time"][i],
            "temp_min_c": daily["temperature_2m_min"][i],
            "temp_max_c": daily["temperature_2m_max"][i],
            "precipitation_mm": daily["precipitation_sum"][i],
            "wind_max_kmh": daily["wind_speed_10m_max"][i],
            "weather_code": daily["weather_code"][i],
        }
        # prvi dan je današnji, a prikazuju se naredna tri
        for i in range(1, FORECAST_DAYS + 1)
    ]
    hours = [
        {
            "time": time,
            "weather_code": hourly["weather_code"][i],
            "wind_kmh": hourly["wind_speed_10m"][i],
            "precipitation_mm": hourly["precipitation"][i],
        }
        for i, time in enumerate(hourly["time"])
    ]
    return {
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "current": {
            "temperature_c": current["temperature_2m"],
            "wind_kmh": current["wind_speed_10m"],
            "precipitation_mm": current["precipitation"],
            "visibility_m": current["visibility"],
            "weather_code": current["weather_code"],
        },
        "daily": days,
        "hourly": hours,
    }


def _read(key):
    try:
        value = redis_client.get(key)
    except RedisError as error:
        log.warning("Keš prognoze nije dostupan: %s", error)
        return None
    if value is None:
        return None
    try:
        return json.loads(value)
    except ValueError:
        return None


def _write(key, forecast, seconds):
    try:
        redis_client.set(key, json.dumps(forecast), ex=seconds)
    except RedisError as error:
        log.warning("Upis prognoze u keš nije uspeo: %s", error)
