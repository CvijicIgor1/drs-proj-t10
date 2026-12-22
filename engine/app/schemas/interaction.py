from marshmallow import EXCLUDE, Schema, fields, validate

from .trail import MESSAGES


class RatingInputSchema(Schema):
    """Ocena staze: ceo broj od 1 do 5 (#16)."""

    class Meta:
        unknown = EXCLUDE

    value = fields.Integer(
        required=True, strict=True, error_messages=MESSAGES,
        validate=validate.Range(min=1, max=5, error="Ocena mora biti ceo broj od 1 do 5."),
    )
