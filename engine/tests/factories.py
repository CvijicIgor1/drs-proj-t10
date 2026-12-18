from datetime import date
from itertools import count

from app.models.users import Gender, RoleRequest, User
from tests.models import RepositoryItem

_sequence = count(1)


def make_repository_item(name="test"):
    return RepositoryItem(name=name)


def make_user(**overrides):
    data = {
        "first_name": "Pera",
        "last_name": "Peric",
        "email": f"user{next(_sequence)}@example.com",
        "birth_date": date(1990, 1, 1),
        "gender": Gender.MUSKI,
        "country": "Srbija",
        "street": "Knez Mihailova",
        "street_number": "12a",
    }
    data.update(overrides)
    password = data.pop("password", "Lozinka123")
    user = User(**data)
    user.set_password(password)
    return user


def make_role_request(user, **overrides):
    return RoleRequest(user_id=user.id, **overrides)


# TODO: Add make_trail once the Trail model and its required fields are finalized.