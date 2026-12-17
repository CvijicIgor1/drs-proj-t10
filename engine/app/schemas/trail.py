from decimal import Decimal

from marshmallow import Schema, ValidationError, fields, post_load, validate, validates_schema

from app.models.enums import Difficulty, Season, TimeOfDay, TrailType
from app.repositories.trail_repository import SORTS, TrailFilters


def _values(enum):
    return [e.value for e in enum]


class TrimmedString(fields.String):
    """Tekst bez razmaka na početku i kraju. Prazan tekst posle toga je greška."""

    def _deserialize(self, value, attr, data, **kwargs):
        value = super()._deserialize(value, attr, data, **kwargs).strip()
        if not value:
            raise ValidationError("Polje ne sme biti prazno.")
        return value


REQUIRED = {"required": "Polje je obavezno.", "null": "Polje je obavezno."}


def _one_of(enum):
    return validate.OneOf(_values(enum), error="Dozvoljene vrednosti: {choices}.")


# --- ulaz ---

class TrailStepInputSchema(Schema):
    title = TrimmedString(required=True, validate=validate.Length(max=200), error_messages=REQUIRED)
    description = TrimmedString(
        required=True, validate=validate.Length(max=2000), error_messages=REQUIRED
    )


class TrailInputSchema(Schema):
    """Podaci za dodavanje i izmenu staze. Pravila su iz #13."""

    name = TrimmedString(
        required=True, validate=validate.Length(min=3, max=200), error_messages=REQUIRED
    )
    massif_id = fields.Integer(required=True, strict=True, error_messages=REQUIRED)
    trail_type = fields.String(required=True, validate=_one_of(TrailType), error_messages=REQUIRED)
    difficulty = fields.String(
        required=True, validate=_one_of(Difficulty), error_messages=REQUIRED
    )

    length_km = fields.Decimal(
        required=True, places=2,
        validate=validate.Range(min=Decimal("0"), max=Decimal("9999.99"), min_inclusive=False,
                                error="Dužina mora biti veća od 0 km."),
        error_messages=REQUIRED,
    )
    elevation_gain_m = fields.Integer(
        required=True, strict=True,
        validate=validate.Range(min=0, max=20000, error="Uspon mora biti 0 ili više metara."),
        error_messages=REQUIRED,
    )
    peak_elevation_m = fields.Integer(
        required=True, strict=True,
        validate=validate.Range(min=0, max=9000, error="Visina mora biti od 0 do 9000 m."),
        error_messages=REQUIRED,
    )
    peak_lat = fields.Decimal(
        required=True, places=6,
        validate=validate.Range(min=-90, max=90, error="Geografska širina mora biti od -90 do 90."),
        error_messages=REQUIRED,
    )
    peak_lon = fields.Decimal(
        required=True, places=6,
        validate=validate.Range(min=-180, max=180,
                                error="Geografska dužina mora biti od -180 do 180."),
        error_messages=REQUIRED,
    )

    seasons = fields.List(
        fields.String(validate=_one_of(Season)),
        required=True,
        validate=validate.Length(min=1, error="Izaberite bar jednu sezonu."),
        error_messages=REQUIRED,
    )
    start_time_of_day = fields.String(
        required=True, validate=_one_of(TimeOfDay), error_messages=REQUIRED
    )
    duration_min = fields.Integer(
        required=True, strict=True,
        validate=validate.Range(min=1, max=60 * 24 * 14, error="Trajanje mora biti veće od 0."),
        error_messages=REQUIRED,
    )
    group_size_min = fields.Integer(
        required=True, strict=True,
        validate=validate.Range(min=1, max=500, error="Grupa mora imati bar jednu osobu."),
        error_messages=REQUIRED,
    )
    group_size_max = fields.Integer(
        required=True, strict=True,
        validate=validate.Range(min=1, max=500, error="Grupa mora imati bar jednu osobu."),
        error_messages=REQUIRED,
    )
    equipment = fields.List(
        TrimmedString(validate=validate.Length(max=100)),
        load_default=list,
        validate=validate.Length(max=50),
    )
    steps = fields.List(
        fields.Nested(TrailStepInputSchema),
        required=True,
        validate=validate.Length(min=1, max=50, error="Staza mora imati bar jednu deonicu."),
        error_messages=REQUIRED,
    )

    is_marked = fields.Boolean(load_default=False)
    has_water_source = fields.Boolean(load_default=False)
    has_mountain_hut = fields.Boolean(load_default=False)
    is_kid_friendly = fields.Boolean(load_default=False)
    pets_allowed = fields.Boolean(load_default=False)

    @validates_schema
    def check_group_size(self, data, **kwargs):
        low, high = data.get("group_size_min"), data.get("group_size_max")
        if low is not None and high is not None and low > high:
            raise ValidationError("Grupa „od“ ne sme biti veća od „do“.", "group_size_max")

    @post_load
    def unique_seasons(self, data, **kwargs):
        # Redosled kao u enumu, bez ponavljanja
        data["seasons"] = [s for s in _values(Season) if s in data["seasons"]]
        return data


class TrailQuerySchema(Schema):
    """Parametri liste: ?q=&massif_id=&difficulty=&type=&author_id=&sort=&page=&per_page="""

    q = fields.String(load_default=None)
    massif_id = fields.Integer(load_default=None)
    difficulty = fields.String(load_default=None, validate=_one_of(Difficulty))
    trail_type = fields.String(load_default=None, data_key="type", validate=_one_of(TrailType))
    author_id = fields.Integer(load_default=None)
    sort = fields.String(
        load_default="newest",
        validate=validate.OneOf(list(SORTS), error="Dozvoljene vrednosti: {choices}."),
    )
    page = fields.Integer(load_default=1, validate=validate.Range(min=1))
    per_page = fields.Integer(load_default=20, validate=validate.Range(min=1, max=100))

    @post_load
    def to_filters(self, data, **kwargs):
        filters = TrailFilters(
            q=data["q"], massif_id=data["massif_id"], difficulty=data["difficulty"],
            trail_type=data["trail_type"], author_id=data["author_id"],
        )
        return {"filters": filters, "sort": data["sort"],
                "page": data["page"], "per_page": data["per_page"]}


# --- izlaz ---

class MassifSchema(Schema):
    id = fields.Integer()
    name = fields.String()


class AuthorSummarySchema(Schema):
    """Kratki podaci o autoru, bez email-a. Nazivi polja prate User iz #39."""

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
    # Popunjava servis. Dok #16 nije gotov: null, 0 i 0.
    rating_avg = fields.Float(allow_none=True)
    rating_count = fields.Integer()
    favorites_count = fields.Integer()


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
