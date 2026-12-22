from marshmallow import EXCLUDE, Schema, fields, pre_load, validate

from ..models.users import Role, RoleRequestStatus

MESSAGES = {
    "required": "Polje je obavezno.",
    "null": "Polje je obavezno.",
    "invalid": "Neispravna vrednost.",
}


class RejectRoleRequestSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    reason = fields.String(
        required=True,
        validate=validate.Length(min=1, max=1000, error="Unesite razlog do 1000 karaktera."),
        error_messages=MESSAGES,
    )

    @pre_load
    def trim_reason(self, data, **kwargs):
        if isinstance(data, dict) and isinstance(data.get("reason"), str):
            data = {**data, "reason": data["reason"].strip()}
        return data


class RoleRequestQuerySchema(Schema):
    class Meta:
        unknown = EXCLUDE

    status = fields.Enum(
        RoleRequestStatus,
        by_value=True,
        allow_none=True,
        load_default=None,
        error_messages=MESSAGES,
    )

    @pre_load
    def drop_empty(self, data, **kwargs):
        return {key: value for key, value in data.items() if value.strip()}


class AdminUserQuerySchema(Schema):
    class Meta:
        unknown = EXCLUDE

    q = fields.String(load_default=None, allow_none=True)
    role = fields.Enum(
        Role,
        by_value=True,
        load_default=None,
        allow_none=True,
        error_messages=MESSAGES,
    )

    @pre_load
    def drop_empty(self, data, **kwargs):
        return {key: value for key, value in data.items() if value.strip()}


class RoleRequestUserSchema(Schema):
    id = fields.Integer()
    first_name = fields.String()
    last_name = fields.String()
    email = fields.Email()
    role = fields.Enum(Role, by_value=True)


class RoleRequestSchema(Schema):
    id = fields.Integer()
    user_id = fields.Integer()
    status = fields.Enum(RoleRequestStatus, by_value=True)
    rejection_reason = fields.String(allow_none=True)
    decided_by = fields.Integer(allow_none=True)
    decided_at = fields.DateTime(allow_none=True)
    created_at = fields.DateTime()
    user = fields.Nested(RoleRequestUserSchema)


class AdminUserSchema(Schema):
    id = fields.Integer()
    first_name = fields.String()
    last_name = fields.String()
    email = fields.Email()
    role = fields.Enum(Role, by_value=True)
    image_url = fields.String(allow_none=True)
    created_at = fields.DateTime()
