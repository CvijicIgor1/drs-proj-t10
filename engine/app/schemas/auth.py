from datetime import date

from marshmallow import EXCLUDE, Schema, ValidationError, fields, pre_load, validate

from ..models.users import Gender, Role

MESSAGES = {
    "required": "Polje je obavezno.",
    "null": "Polje je obavezno.",
    "invalid": "Neispravna vrednost.",
}


def _text(max_length):
    return fields.String(
        required=True,
        validate=validate.Length(
            min=1, max=max_length, error="Dužina nije u dozvoljenim granicama."
        ),
        error_messages=MESSAGES,
    )


def _validate_birth_date(value):
    if value >= date.today():
        raise ValidationError("Datum rođenja mora biti u prošlosti.")


def _validate_password(value):
    if len(value) < 8:
        raise ValidationError("Lozinka mora imati najmanje 8 karaktera.")
    if len(value.encode("utf-8")) > 72:
        raise ValidationError("Lozinka je predugačka (najviše 72 bajta).")


class RegisterSchema(Schema):
    class Meta:
        unknown = EXCLUDE  # polje "role" iz zahteva se ignoriše

    first_name = _text(80)
    last_name = _text(80)
    email = fields.Email(
        required=True,
        validate=validate.Length(max=255),
        error_messages={**MESSAGES, "invalid": "Neispravan format."},
    )
    birth_date = fields.Date(
        required=True,
        validate=_validate_birth_date,
        error_messages={**MESSAGES, "invalid": "Neispravan datum."},
    )
    gender = fields.Enum(
        Gender,
        by_value=True,
        required=True,
        error_messages={**MESSAGES, "unknown": "Nepoznata vrednost."},
    )
    country = _text(80)
    street = _text(120)
    street_number = _text(20)
    password = fields.String(
        required=True,
        validate=_validate_password,
        error_messages=MESSAGES,
    )

    @pre_load
    def strip_strings(self, data, **kwargs):
        if not isinstance(data, dict):
            return data
        return {
            key: value.strip() if isinstance(value, str) and key != "password" else value
            for key, value in data.items()
        }


class LoginSchema(Schema):
    email = fields.Email(
        required=True,
        error_messages={**MESSAGES, "invalid": "Neispravan format."},
    )
    password = fields.String(required=True, error_messages=MESSAGES)

# zasto userschema nema hashPassword jer ne zelimo da izadje iz API-ja, a u bazi je sacuvana hashovana lozinka
class UserSchema(Schema):
    id = fields.Int()
    first_name = fields.String()
    last_name = fields.String()
    email = fields.String()
    birth_date = fields.Date()
    gender = fields.Enum(Gender, by_value=True)
    country = fields.String()
    street = fields.String()
    street_number = fields.String()
    role = fields.Enum(Role, by_value=True)
    image_url = fields.String(allow_none=True)
    created_at = fields.DateTime()
    
class PasswordChangeSchema(Schema):
    current_password = fields.String(required=True, error_messages=MESSAGES)
    new_password = fields.String(
        required=True,
        validate=_validate_password,
        error_messages=MESSAGES,
    )


def profile_update_schema():
    """RegisterSchema bez lozinke, gde su sva polja opciona (za PATCH).

    Polja role i password iz zahteva se ignorišu (unknown=EXCLUDE), pa se
    uloga ne može menjati ovim putem.
    """
    return RegisterSchema(partial=True, exclude=("password",))