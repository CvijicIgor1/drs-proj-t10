from decimal import Decimal

from marshmallow import (
    EXCLUDE, Schema, ValidationError, fields, post_load, pre_load, validate, validates_schema,
)

from ..models.enums import Difficulty, Season, TimeOfDay, TrailType
from ..repositories.trail_repository import DEFAULT_SORT, SORTS, TrailFilters

MESSAGES = {
    "required": "Polje je obavezno.",
    "null": "Polje je obavezno.",
    "invalid": "Neispravna vrednost.",
    "too_large": "Neispravna vrednost.",
    "special": "Neispravna vrednost.",
}


def _values(enum):
    return [e.value for e in enum]


def _one_of(values):
    return validate.OneOf(values, error="Dozvoljene vrednosti: {choices}.")


def _max_length(limit):
    return validate.Length(max=limit, error="Najviše {max} karaktera.")


class TrimmedString(fields.String):
    """Tekst bez razmaka na početku i kraju. Prazan tekst posle toga je greška."""

    def _deserialize(self, value, attr, data, **kwargs):
        value = super()._deserialize(value, attr, data, **kwargs).strip()
        if not value:
            raise ValidationError("Polje ne sme biti prazno.")
        return value


def _text(max_length):
    return TrimmedString(
        required=True, validate=_max_length(max_length), error_messages=MESSAGES
    )


def _choice(enum):
    return fields.String(
        required=True, validate=_one_of(_values(enum)), error_messages=MESSAGES
    )


def _integer(low, high, error):
    return fields.Integer(
        required=True, strict=True, error_messages=MESSAGES,
        validate=validate.Range(min=low, max=high, error=error),
    )


def _coordinate(limit, name):
    return fields.Decimal(
        required=True, places=6, error_messages=MESSAGES,
        validate=validate.Range(
            min=-limit, max=limit, error=f"{name} mora biti od -{limit} do {limit}."
        ),
    )


def _flag():
    return fields.Boolean(load_default=False, error_messages=MESSAGES)


# --- ulaz ---

class TrailStepInputSchema(Schema):
    error_messages = {"type": "Neispravna vrednost."}

    class Meta:
        unknown = EXCLUDE  # klijent pri izmeni sme da vrati i `position`

    title = _text(200)
    description = _text(2000)


class TrailInputSchema(Schema):
    """Podaci za dodavanje i izmenu staze. Pravila su iz #13."""

    class Meta:
        unknown = EXCLUDE

    name = _text(200)
    massif_id = fields.Integer(required=True, strict=True, error_messages=MESSAGES)
    trail_type = _choice(TrailType)
    difficulty = _choice(Difficulty)

    length_km = fields.Decimal(
        required=True, places=2, error_messages=MESSAGES,
        validate=validate.Range(
            min=Decimal("0"), max=Decimal("9999.99"), min_inclusive=False,
            error="Dužina mora biti veća od 0 i najviše 9999,99 km.",
        ),
    )
    elevation_gain_m = _integer(0, 20000, "Uspon mora biti od 0 do 20000 m.")
    peak_elevation_m = _integer(0, 9000, "Visina mora biti od 0 do 9000 m.")
    peak_lat = _coordinate(90, "Geografska širina")
    peak_lon = _coordinate(180, "Geografska dužina")

    seasons = fields.List(
        fields.String(validate=_one_of(_values(Season)), error_messages=MESSAGES),
        required=True, error_messages=MESSAGES,
        validate=validate.Length(min=1, error="Izaberite bar jednu sezonu."),
    )
    start_time_of_day = _choice(TimeOfDay)
    duration_min = _integer(1, 14 * 24 * 60, "Trajanje mora biti veće od 0 i najviše 14 dana.")
    group_size_min = _integer(1, 500, "Grupa mora imati od 1 do 500 osoba.")
    group_size_max = _integer(1, 500, "Grupa mora imati od 1 do 500 osoba.")
    equipment = fields.List(
        TrimmedString(validate=_max_length(100), error_messages=MESSAGES),
        load_default=list, error_messages=MESSAGES,
        validate=validate.Length(max=50, error="Najviše {max} stavki."),
    )
    steps = fields.List(
        fields.Nested(TrailStepInputSchema),
        required=True, error_messages=MESSAGES,
        validate=validate.Length(min=1, max=50, error="Staza mora imati od 1 do 50 deonica."),
    )

    is_marked = _flag()
    has_water_source = _flag()
    has_mountain_hut = _flag()
    is_kid_friendly = _flag()
    pets_allowed = _flag()

    @validates_schema
    def check_group_size(self, data, **kwargs):
        if data["group_size_min"] > data["group_size_max"]:
            raise ValidationError("Grupa „od“ ne sme biti veća od „do“.", "group_size_max")

    @post_load
    def unique_seasons(self, data, **kwargs):
        # Redosled kao u enumu, bez ponavljanja
        data["seasons"] = [s for s in _values(Season) if s in data["seasons"]]
        return data


class TrailQuerySchema(Schema):
    """Filteri i sortiranje liste. `page` i `per_page` čita pagination_params()."""

    class Meta:
        unknown = EXCLUDE

    q = fields.String()
    massif_id = fields.Integer(error_messages=MESSAGES)
    difficulty = fields.String(validate=_one_of(_values(Difficulty)))
    trail_type = fields.String(data_key="type", validate=_one_of(_values(TrailType)))
    author_id = fields.Integer(error_messages=MESSAGES)
    sort = fields.String(load_default=DEFAULT_SORT, validate=_one_of(list(SORTS)))

    @pre_load
    def drop_empty(self, data, **kwargs):
        # ?difficulty= znači isto što i izostavljen filter
        return {key: value for key, value in data.items() if value.strip()}

    @post_load
    def to_filters(self, data, **kwargs):
        sort = data.pop("sort")
        return {"filters": TrailFilters(**data), "sort": sort}


# --- izlaz ---

class MassifSchema(Schema):
    id = fields.Integer()
    name = fields.String()


class AuthorSummarySchema(Schema):
    """Kratki podaci o autoru, bez email-a."""

    id = fields.Integer()
    first_name = fields.String()
    last_name = fields.String()
    image_url = fields.String(allow_none=True)


class TrailStepSchema(Schema):
    position = fields.Integer()
    title = fields.String()
    description = fields.String()


class TrailListItemSchema(Schema):
    """Staza u listi: dovoljno za karticu."""

    id = fields.Integer()
    name = fields.String()
    massif = fields.Nested(MassifSchema)
    author = fields.Nested(AuthorSummarySchema)
    trail_type = fields.String()
    difficulty = fields.String()
    length_km = fields.Float()
    elevation_gain_m = fields.Integer()
    peak_elevation_m = fields.Integer()
    duration_min = fields.Integer()
    image_url = fields.String()
    created_at = fields.DateTime()
    # Popunjava TrailService.attach_stats
    rating_avg = fields.Float(allow_none=True)
    rating_count = fields.Integer()
    favorites_count = fields.Integer()


class ViewerSchema(Schema):
    """Stanje staze za prijavljenog korisnika (#16)."""

    rating = fields.Integer(allow_none=True)
    is_favorite = fields.Boolean()
    is_following = fields.Boolean()


class TrailDetailSchema(TrailListItemSchema):
    """Cela staza za stranicu staze."""

    peak_lat = fields.Float()
    peak_lon = fields.Float()
    seasons = fields.List(fields.String())
    start_time_of_day = fields.String()
    group_size_min = fields.Integer()
    group_size_max = fields.Integer()
    equipment = fields.List(fields.String())
    steps = fields.List(fields.Nested(TrailStepSchema))
    is_marked = fields.Boolean()
    has_water_source = fields.Boolean()
    has_mountain_hut = fields.Boolean()
    is_kid_friendly = fields.Boolean()
    pets_allowed = fields.Boolean()
    updated_at = fields.DateTime()
    # Popunjava TrailService.attach_viewer
    viewer = fields.Nested(ViewerSchema)
