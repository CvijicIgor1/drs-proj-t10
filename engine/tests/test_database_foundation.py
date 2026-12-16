from enum import StrEnum

import pytest
from sqlalchemy import (
    CheckConstraint,
    Column,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    UniqueConstraint,
    select,
    text,
)
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.enums import db_enum


class RouteKind(StrEnum):
    PEAK = "uspon_na_vrh"
    LOOP = "kruzna"


def test_constraint_naming_convention():
    metadata = MetaData(naming_convention=db.metadata.naming_convention)
    Table("parents", metadata, Column("id", Integer, primary_key=True))
    children = Table(
        "children",
        metadata,
        Column("id", Integer, primary_key=True),
        Column("parent_id", Integer, ForeignKey("parents.id")),
        Column("code", String, unique=True),
        Column("rank", Integer, index=True),
        CheckConstraint("rank >= 0", name="rank_nonnegative"),
    )

    assert children.primary_key.name == "pk_children"
    assert next(iter(children.foreign_key_constraints)).name == "fk_children_parent_id_parents"
    assert next(c for c in children.constraints if isinstance(c, UniqueConstraint)).name == "uq_children_code"
    assert next(c for c in children.constraints if isinstance(c, CheckConstraint)).name == "ck_children_rank_nonnegative"
    assert next(iter(children.indexes)).name == "ix_children_rank"


def test_db_enum_stores_values_and_rejects_invalid_values(session):
    metadata = MetaData(naming_convention=db.metadata.naming_convention)
    table = Table(
        "test_enum_values",
        metadata,
        Column("id", Integer, primary_key=True),
        Column("kind", db_enum(RouteKind, "route_kind"), nullable=False),
    )
    table.create(bind=session.connection())
    session.execute(table.insert().values(id=1, kind=RouteKind.PEAK))

    assert session.execute(text("SELECT kind FROM test_enum_values WHERE id = 1")).scalar_one() == "uspon_na_vrh"
    assert session.execute(select(table.c.kind)).scalar_one() is RouteKind.PEAK
    assert next(c for c in table.constraints if isinstance(c, CheckConstraint)).name == "ck_test_enum_values_route_kind"

    with pytest.raises(IntegrityError):
        with session.begin_nested():
            session.execute(text("INSERT INTO test_enum_values (id, kind) VALUES (2, 'PEAK')"))