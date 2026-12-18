from app.models.users import Role
from tests.factories import make_user


def test_email_is_lowercased_and_trimmed():
    assert make_user(email="  Pera@Example.COM ").email == "pera@example.com"


def test_password_is_hashed_and_checked():
    user = make_user(password="Tajna123")
    assert user.password_hash != "Tajna123"
    assert user.check_password("Tajna123")
    assert not user.check_password("pogresna")


def test_default_role_is_planinar(session):
    user = make_user()
    session.add(user)
    session.flush()
    assert user.role is Role.PLANINAR