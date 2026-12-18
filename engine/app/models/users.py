from datetime import UTC, datetime
from enum import StrEnum

import bcrypt
from sqlalchemy import Index, text
from sqlalchemy.orm import validates

from ..extensions import db
from .enums import db_enum


class Role(StrEnum):
    PLANINAR = "planinar"
    AUTOR = "autor"
    ADMINISTRATOR = "administrator"


class Gender(StrEnum):
    MUSKI = "muski"
    ZENSKI = "zenski"
    DRUGO = "drugo"


class RoleRequestStatus(StrEnum):
    NA_CEKANJU = "na_cekanju"
    ODOBREN = "odobren"
    ODBIJEN = "odbijen"


def _utcnow():
    return datetime.now(UTC)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(80), nullable=False)
    last_name = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(255), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    birth_date = db.Column(db.Date, nullable=False)
    gender = db.Column(db_enum(Gender, "gender"), nullable=False)
    country = db.Column(db.String(80), nullable=False)
    street = db.Column(db.String(120), nullable=False)
    street_number = db.Column(db.String(20), nullable=False)
    role = db.Column(
        db_enum(Role, "role"),
        nullable=False,
        default=Role.PLANINAR,
        server_default=Role.PLANINAR.value,
    )
    image_url = db.Column(db.String(500))
    image_public_id = db.Column(db.String(255))
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)

    @validates("email")
    def _normalize_email(self, key, value):
        return value.strip().lower()

    def set_password(self, password):
        self.password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

    def check_password(self, password):
        return bcrypt.checkpw(password.encode(), self.password_hash.encode())


class RoleRequest(db.Model):
    __tablename__ = "role_requests"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    status = db.Column(
        db_enum(RoleRequestStatus, "role_request_status"),
        nullable=False,
        default=RoleRequestStatus.NA_CEKANJU,
        server_default=RoleRequestStatus.NA_CEKANJU.value,
    )
    rejection_reason = db.Column(db.Text)
    decided_by = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"))
    decided_at = db.Column(db.DateTime(timezone=True))
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)

    user = db.relationship("User", foreign_keys=[user_id])
    decider = db.relationship("User", foreign_keys=[decided_by])

    __table_args__ = (
        Index(
            "uq_role_requests_pending",
            "user_id",
            unique=True,
            postgresql_where=text("status = 'na_cekanju'"),
        ),
    )