"""Ograničenja u bazi za ocene, omiljene, praćenje i komentare (#41)."""
from datetime import datetime

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import DataError, IntegrityError

from app.models import Comment, Favorite, Follow, Rating, Trail, User
from tests.factories import (
    make_comment,
    make_favorite,
    make_follow,
    make_massif,
    make_rating,
    make_trail,
    make_user,
)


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
    """Vreme koje je baza upisala: datetime sa vremenskom zonom, a ne bilo šta što nije None."""
    assert isinstance(value, datetime)
    assert value.tzinfo is not None


def _insert_link(session, model, user, trail):
    """Upis direktno u tabelu, da bi se proverio primarni ključ u bazi, a ne identity map."""
    session.execute(model.__table__.insert().values(user_id=user.id, trail_id=trail.id))


# --- Rating ---

def test_valid_rating_is_saved(session, hiker, trail):
    rating = make_rating(hiker, trail, value=4)
    session.add(rating)
    session.flush()
    session.expire_all()

    stored = session.get(Rating, rating.id)
    assert stored.value == 4
    assert stored.user_id == hiker.id
    assert stored.trail_id == trail.id
    _assert_saved_time(stored.created_at)
    _assert_saved_time(stored.updated_at)


@pytest.mark.parametrize("value", [1, 5])
def test_rating_accepts_boundary_values(session, hiker, trail, value):
    session.add(make_rating(hiker, trail, value=value))
    session.flush()

    assert _count(session, Rating) == 1


@pytest.mark.parametrize("value", [0, 6, -1, None])
def test_database_rejects_invalid_rating_value(session, hiker, trail, value):
    session.add(make_rating(hiker, trail, value=value))

    with pytest.raises(IntegrityError):
        session.flush()


def test_user_can_rate_trail_only_once(session, hiker, trail):
    session.add(make_rating(hiker, trail, value=3))
    session.flush()

    with pytest.raises(IntegrityError):
        with session.begin_nested():
            session.add(make_rating(hiker, trail, value=5))

    assert _count(session, Rating) == 1


def test_different_users_can_rate_same_trail(session, hiker, trail):
    other = make_user()
    session.add_all([make_rating(hiker, trail, value=2), make_rating(other, trail, value=5)])
    session.flush()

    assert _count(session, Rating) == 2


def test_user_can_rate_different_trails(session, author, hiker, trail):
    second_trail = make_trail(author, make_massif("Tara"), name="Banjska stena")
    session.add_all([make_rating(hiker, trail), make_rating(hiker, second_trail)])
    session.flush()

    assert _count(session, Rating) == 2


@pytest.mark.parametrize("missing", ["user", "trail"])
def test_rating_requires_user_and_trail(session, hiker, trail, missing):
    rating = make_rating(hiker, trail)
    setattr(rating, missing, None)
    session.add(rating)

    with pytest.raises(IntegrityError):
        session.flush()


# --- Favorite i Follow ---

@pytest.mark.parametrize("model, factory", [
    (Favorite, make_favorite),
    (Follow, make_follow),
], ids=["favorite", "follow"])
def test_link_is_saved_with_date(session, hiker, trail, model, factory):
    session.add(factory(hiker, trail))
    session.flush()
    session.expire_all()

    stored = session.get(model, (hiker.id, trail.id))
    assert stored is not None
    _assert_saved_time(stored.created_at)


@pytest.mark.parametrize("model, factory", [
    (Favorite, make_favorite),
    (Follow, make_follow),
], ids=["favorite", "follow"])
def test_database_rejects_duplicate_link(session, hiker, trail, model, factory):
    session.add(factory(hiker, trail))
    session.flush()

    with pytest.raises(IntegrityError):
        with session.begin_nested():
            _insert_link(session, model, hiker, trail)

    assert _count(session, model) == 1


@pytest.mark.parametrize("model", [Favorite, Follow], ids=["favorite", "follow"])
def test_link_requires_existing_user_and_trail(session, hiker, trail, model):
    with pytest.raises(IntegrityError):
        with session.begin_nested():
            session.execute(model.__table__.insert().values(user_id=hiker.id, trail_id=999_999))

    with pytest.raises(IntegrityError):
        with session.begin_nested():
            session.execute(model.__table__.insert().values(user_id=999_999, trail_id=trail.id))


def test_favorite_and_follow_are_independent(session, hiker, trail):
    session.add_all([make_favorite(hiker, trail), make_follow(hiker, trail)])
    session.flush()

    assert _count(session, Favorite) == 1
    assert _count(session, Follow) == 1


# --- Comment ---

def test_valid_comment_is_saved_without_image(session, hiker, trail):
    comment = make_comment(hiker, trail)
    session.add(comment)
    session.flush()
    session.expire_all()

    stored = session.get(Comment, comment.id)
    assert stored.title == "Odlična staza"
    assert stored.body == "Lepo obeležena."
    assert stored.user_id == hiker.id
    assert stored.trail_id == trail.id
    assert stored.image_url is None
    assert stored.image_public_id is None
    _assert_saved_time(stored.created_at)


def test_comment_with_image_is_saved(session, hiker, trail):
    comment = make_comment(
        hiker,
        trail,
        image_url="https://res.cloudinary.com/demo/image/upload/komentar.jpg",
        image_public_id="komentar",
    )
    session.add(comment)
    session.flush()
    session.expire_all()

    stored = session.get(Comment, comment.id)
    assert stored.image_url.endswith("komentar.jpg")
    assert stored.image_public_id == "komentar"


def test_comment_title_can_have_120_characters(session, hiker, trail):
    session.add(make_comment(hiker, trail, title="a" * 120))
    session.flush()

    assert _count(session, Comment) == 1


def test_database_rejects_comment_title_longer_than_120(session, hiker, trail):
    session.add(make_comment(hiker, trail, title="a" * 121))

    with pytest.raises(DataError):
        session.flush()


@pytest.mark.parametrize("field", ["title", "body", "user", "trail"])
def test_comment_requires_field(session, hiker, trail, field):
    comment = make_comment(hiker, trail)
    setattr(comment, field, None)
    session.add(comment)

    with pytest.raises(IntegrityError):
        session.flush()


def test_many_comments_per_user_and_trail_are_allowed(session, hiker, trail):
    session.add_all([make_comment(hiker, trail, title=f"Komentar {i}") for i in range(3)])
    session.flush()

    assert _count(session, Comment) == 3


# --- Kolone, indeksi i brisanje ---

@pytest.mark.parametrize("model", [Rating, Favorite, Follow, Comment],
                         ids=lambda m: m.__tablename__)
def test_created_at_is_timezone_aware_column_with_default(model):
    column = model.__table__.columns.get("created_at")
    assert column is not None, "created_at nije kolona u tabeli"
    assert column.type.timezone is True
    assert column.nullable is False
    assert column.server_default is not None


@pytest.mark.parametrize("model", [Rating, Favorite, Follow, Comment],
                         ids=lambda m: m.__tablename__)
def test_trail_id_is_indexed(model):
    indexed_columns = [
        [column.name for column in index.columns] for index in model.__table__.indexes
    ]
    assert ["trail_id"] in indexed_columns


def _add_all_interactions(session, user, trail):
    session.add_all([
        make_rating(user, trail),
        make_favorite(user, trail),
        make_follow(user, trail),
        make_comment(user, trail),
    ])
    session.flush()


def test_deleting_user_deletes_interactions_in_database(session, hiker, trail):
    _add_all_interactions(session, hiker, trail)

    # Brisanje direktno u bazi, da se proveri ON DELETE CASCADE, a ne ORM
    session.execute(User.__table__.delete().where(User.id == hiker.id))
    session.expire_all()

    for model in (Rating, Favorite, Follow, Comment):
        assert _count(session, model) == 0, model.__tablename__
    assert _count(session, Trail) == 1


def test_deleting_trail_deletes_interactions_in_database(session, hiker, trail):
    _add_all_interactions(session, hiker, trail)

    session.execute(Trail.__table__.delete().where(Trail.id == trail.id))
    session.expire_all()

    for model in (Rating, Favorite, Follow, Comment):
        assert _count(session, model) == 0, model.__tablename__
    assert _count(session, User) == 2


def test_deleting_trail_through_orm_deletes_interactions(session, hiker, trail):
    _add_all_interactions(session, hiker, trail)

    session.delete(trail)
    session.flush()
    session.expire_all()

    for model in (Rating, Favorite, Follow, Comment):
        assert _count(session, model) == 0, model.__tablename__
