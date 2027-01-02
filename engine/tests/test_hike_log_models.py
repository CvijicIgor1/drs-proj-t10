"""Ograničenja u bazi za dnevnik prelazaka i obaveštenja (#42)."""
from datetime import date, datetime
from decimal import Decimal

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.models import HikeLog, Notification, Trail, User
from tests.factories import make_hike_log, make_massif, make_notification, make_trail, make_user


@pytest.fixture
def author(session):
    user = make_user(role="autor")
    session.add(user)
    session.flush()
    return user


@pytest.fixture
def hiker(session):
    user = make_user()
    session.add(user)
    session.flush()
    return user


@pytest.fixture
def trail(session, author):
    trail = make_trail(author, make_massif())
    session.add(trail)
    session.flush()
    return trail


def _count(session, model):
    return session.execute(select(func.count()).select_from(model)).scalar_one()


def _assert_saved_time(value):
    assert isinstance(value, datetime)
    assert value.tzinfo is not None


def _indexed_columns(model):
    return [[column.name for column in index.columns] for index in model.__table__.indexes]


# --- HikeLog ---

def test_hike_log_is_saved_without_image(session, hiker, trail):
    log = make_hike_log(hiker, trail)
    session.add(log)
    session.flush()
    session.expire_all()

    stored = session.get(HikeLog, log.id)
    assert stored.user_id == hiker.id
    assert stored.trail_id == trail.id
    assert stored.hiked_on == date(2026, 9, 12)
    assert stored.duration_min == 270
    assert stored.distance_km == Decimal("12.50")
    assert stored.weather == "suncano"
    assert stored.image_url is None
    assert stored.image_public_id is None
    _assert_saved_time(stored.created_at)
    _assert_saved_time(stored.updated_at)


def test_hike_log_with_image_is_saved(session, hiker, trail):
    log = make_hike_log(
        hiker, trail,
        image_url="https://res.cloudinary.com/demo/image/upload/planinarska/logs/a.jpg",
        image_public_id="planinarska/logs/a",
    )
    session.add(log)
    session.flush()
    session.expire_all()

    assert session.get(HikeLog, log.id).image_public_id == "planinarska/logs/a"


@pytest.mark.parametrize("weather", ["suncano", "oblacno", "kisa", "sneg", "magla"])
def test_hike_log_accepts_every_weather(session, hiker, trail, weather):
    session.add(make_hike_log(hiker, trail, weather=weather))
    session.flush()

    assert _count(session, HikeLog) == 1


def test_database_rejects_unknown_weather(session, hiker, trail):
    # Upis direktno u tabelu, da proveri CHECK u bazi, a ne Enum u Pythonu.
    with pytest.raises(IntegrityError):
        session.execute(HikeLog.__table__.insert().values(
            user_id=hiker.id, trail_id=trail.id, hiked_on=date(2026, 9, 12),
            duration_min=60, distance_km=5, weather="oluja",
        ))


@pytest.mark.parametrize("field, value", [
    ("duration_min", 0),
    ("duration_min", -30),
    ("distance_km", Decimal("0")),
    ("distance_km", Decimal("-1.5")),
])
def test_database_rejects_non_positive_duration_and_distance(session, hiker, trail, field, value):
    session.add(make_hike_log(hiker, trail, **{field: value}))
    with pytest.raises(IntegrityError):
        session.flush()


@pytest.mark.parametrize("field", ["user", "trail", "hiked_on", "duration_min", "distance_km", "weather"])
def test_hike_log_requires_field(session, hiker, trail, field):
    user = None if field == "user" else hiker
    on_trail = None if field == "trail" else trail
    extra = {} if field in ("user", "trail") else {field: None}
    session.add(make_hike_log(user, on_trail, **extra))
    with pytest.raises(IntegrityError):
        session.flush()


def test_same_user_can_log_same_trail_many_times(session, hiker, author, trail):
    session.add_all([
        make_hike_log(hiker, trail, hiked_on=date(2026, 6, 1)),
        make_hike_log(hiker, trail, hiked_on=date(2026, 6, 1)),
        make_hike_log(author, trail),  # autor beleži i svoju stazu
    ])
    session.flush()

    assert _count(session, HikeLog) == 3


def test_future_date_is_not_checked_by_database(session, hiker, trail):
    """Datum u budućnosti odbija servis (#19), baza ga prima."""
    session.add(make_hike_log(hiker, trail, hiked_on=date(2999, 1, 1)))
    session.flush()

    assert _count(session, HikeLog) == 1


def test_hike_log_indexes():
    indexed = _indexed_columns(HikeLog)
    assert ["trail_id", "duration_min"] in indexed
    assert ["user_id"] in indexed


# --- Notification ---

def test_notification_is_saved_unread(session, hiker, trail):
    notification = make_notification(hiker, trail)
    session.add(notification)
    session.flush()
    session.expire_all()

    stored = session.get(Notification, notification.id)
    assert stored.user_id == hiker.id
    assert stored.trail_id == trail.id
    assert stored.type == "novi_prelazak"
    assert stored.message == "Novi prelazak na stazi Midžor."
    assert stored.is_read is False
    _assert_saved_time(stored.created_at)


def test_notification_is_unread_by_default_in_database(session, hiker, trail):
    session.execute(Notification.__table__.insert().values(
        user_id=hiker.id, trail_id=trail.id, type="nevreme", message="Nevreme na Midžoru.",
    ))

    assert session.execute(select(Notification.is_read)).scalar_one() is False


def test_notification_can_exist_without_trail(session, hiker):
    session.add(make_notification(hiker, None, type="nevreme"))
    session.flush()

    assert _count(session, Notification) == 1


def test_database_rejects_unknown_notification_type(session, hiker, trail):
    with pytest.raises(IntegrityError):
        session.execute(Notification.__table__.insert().values(
            user_id=hiker.id, trail_id=trail.id, type="poruka", message="Zdravo.",
        ))


@pytest.mark.parametrize("field", ["user", "type", "message"])
def test_notification_requires_field(session, hiker, trail, field):
    user = None if field == "user" else hiker
    extra = {} if field == "user" else {field: None}
    session.add(make_notification(user, trail, **extra))
    with pytest.raises(IntegrityError):
        session.flush()


def test_notification_indexes():
    indexed = _indexed_columns(Notification)
    assert ["user_id", "is_read"] in indexed
    assert ["trail_id"] in indexed


# --- Brisanje ---

def _add_log_and_notification(session, user, trail):
    session.add_all([make_hike_log(user, trail), make_notification(user, trail)])
    session.flush()


def test_deleting_trail_in_database_keeps_notifications_without_trail(session, hiker, trail):
    _add_log_and_notification(session, hiker, trail)

    session.execute(Trail.__table__.delete().where(Trail.id == trail.id))
    session.expire_all()

    assert _count(session, HikeLog) == 0
    notification = session.execute(select(Notification)).scalar_one()
    assert notification.trail_id is None
    assert notification.message == "Novi prelazak na stazi Midžor."


def test_deleting_trail_through_orm_keeps_notifications_without_trail(session, hiker, trail):
    _add_log_and_notification(session, hiker, trail)

    session.delete(trail)
    session.flush()
    session.expire_all()

    assert _count(session, HikeLog) == 0
    assert session.execute(select(Notification.trail_id)).scalar_one() is None


def test_deleting_user_deletes_logs_and_notifications(session, hiker, trail):
    _add_log_and_notification(session, hiker, trail)

    session.execute(User.__table__.delete().where(User.id == hiker.id))
    session.expire_all()

    assert _count(session, HikeLog) == 0
    assert _count(session, Notification) == 0
    assert _count(session, Trail) == 1
