"""Ograničenja u bazi za masive, staze i deonice (#40)."""
from decimal import Decimal

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError, StatementError

from app.models import Massif, Trail, TrailStep, User
from tests.factories import make_massif, make_trail, make_user


@pytest.fixture
def author(session):
    user = make_user(role="autor")
    session.add(user)
    session.flush()
    return user


@pytest.fixture
def massif(session):
    massif = make_massif()
    session.add(massif)
    session.flush()
    return massif


def _count(session, model):
    return session.execute(select(func.count()).select_from(model)).scalar_one()


def test_valid_trail_is_saved_with_all_values(session, author, massif):
    trail = make_trail(author, massif, steps=["Prva", "Druga"])
    session.add(trail)
    session.flush()
    session.expire_all()

    stored = session.get(Trail, trail.id)
    assert stored.trail_type == "uspon_na_vrh"
    assert stored.difficulty == "srednja"
    assert stored.seasons == ["leto", "jesen"]
    assert stored.length_km == Decimal("14.50")
    assert stored.peak_lat == Decimal("43.395800")
    assert [s.title for s in stored.steps] == ["Prva", "Druga"]
    assert stored.created_at is not None


@pytest.mark.parametrize("overrides", [
    {"peak_lat": Decimal("95")},
    {"peak_lat": Decimal("-90.5")},
    {"peak_lon": Decimal("181")},
    {"length_km": Decimal("-1")},
    {"length_km": Decimal("0")},
    {"duration_min": 0},
    {"elevation_gain_m": -10},
    {"group_size_min": 8, "group_size_max": 4},
    {"group_size_min": 0},
    {"seasons": []},
    {"seasons": ["leto", "monsun"]},
    {"difficulty": "ekstremna"},
    {"trail_type": "spiralna"},
    {"start_time_of_day": "ponoc"},
    {"peak_lat": None},
    {"peak_lon": None},
], ids=lambda o: ",".join(f"{k}={v}" for k, v in o.items()))
def test_database_rejects_invalid_trail(session, author, massif, overrides):
    session.add(make_trail(author, massif, **overrides))

    with pytest.raises((IntegrityError, StatementError)):
        session.flush()


def test_massif_name_is_unique(session):
    session.add_all([make_massif("Tara"), make_massif("Tara")])

    with pytest.raises(IntegrityError):
        session.flush()


def test_step_position_is_unique_per_trail(session, author, massif):
    trail = make_trail(author, massif, steps=["Prva"])
    session.add(trail)
    session.flush()

    session.add(TrailStep(trail_id=trail.id, position=1, title="Dupla", description="x"))
    with pytest.raises(IntegrityError):
        session.flush()


def test_steps_are_ordered_by_position(session, author, massif):
    trail = make_trail(author, massif, steps=[])
    trail.steps.extend([
        TrailStep(position=2, title="Druga", description="x"),
        TrailStep(position=1, title="Prva", description="x"),
    ])
    session.add(trail)
    session.flush()
    session.expire_all()

    assert [s.position for s in session.get(Trail, trail.id).steps] == [1, 2]


def test_deleting_trail_deletes_its_steps(session, author, massif):
    trail = make_trail(author, massif, steps=["Prva", "Druga"])
    session.add(trail)
    session.flush()

    session.delete(trail)
    session.flush()

    assert _count(session, TrailStep) == 0


def test_deleting_author_deletes_trails_and_steps_in_database(session, author, massif):
    session.add(make_trail(author, massif, steps=["Prva"]))
    session.flush()

    # Brisanje direktno u bazi, da se proveri ON DELETE CASCADE, a ne ORM
    session.execute(User.__table__.delete().where(User.id == author.id))
    session.expire_all()

    assert _count(session, Trail) == 0
    assert _count(session, TrailStep) == 0
    assert _count(session, Massif) == 1
