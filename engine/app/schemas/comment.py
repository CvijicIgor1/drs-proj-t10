from marshmallow import EXCLUDE, Schema, fields

from .trail import AuthorSummarySchema, _text


class CommentInputSchema(Schema):
    """Novi komentar (#17). Slika stiže posebno, kao `image` u multipart telu."""

    class Meta:
        unknown = EXCLUDE

    title = _text(120)
    body = _text(2000)


class CommentSchema(Schema):
    """Komentar sa imenom i slikom korisnika, bez njegovog email-a."""

    id = fields.Integer()
    trail_id = fields.Integer()
    title = fields.String()
    body = fields.String()
    image_url = fields.String(allow_none=True)
    created_at = fields.DateTime()
    user = fields.Nested(AuthorSummarySchema)
