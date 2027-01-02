"""Odgovor za prognozu staze (#26). Satni podaci (`hourly`) su samo za worker (#29)."""
from marshmallow import Schema, fields


class CurrentWeatherSchema(Schema):
    temperature_c = fields.Float()
    wind_kmh = fields.Float()
    precipitation_mm = fields.Float()
    visibility_m = fields.Float()
    weather_code = fields.Integer()


class DailyWeatherSchema(Schema):
    date = fields.String()
    temp_min_c = fields.Float()
    temp_max_c = fields.Float()
    precipitation_mm = fields.Float()
    wind_max_kmh = fields.Float()
    weather_code = fields.Integer()


class WeatherSchema(Schema):
    status = fields.String()
    fetched_at = fields.String(allow_none=True)
    current = fields.Nested(CurrentWeatherSchema, allow_none=True)
    daily = fields.List(fields.Nested(DailyWeatherSchema))
