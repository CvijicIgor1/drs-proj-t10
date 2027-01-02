from datetime import date
from decimal import Decimal
from itertools import count

from app.models import Massif, Trail, TrailStep
from app.models import Comment, Rating, Favorite, Follow
from app.models import HikeLog, Notification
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


# --- Paket C: staze ---

def make_massif(name="Stara planina"):
    return Massif(name=name)


def make_trail(author, massif, steps=None, **overrides):
    """Nesačuvana staza sa svim obaveznim poljima. `steps` je lista naslova deonica."""
    data = dict(
        author=author,
        massif=massif,
        name="Uspon na Midžor sa Babinog zuba",
        trail_type="uspon_na_vrh",
        difficulty="srednja",
        length_km=Decimal("14.50"),
        elevation_gain_m=850,
        peak_elevation_m=2169,
        peak_lat=Decimal("43.395800"),
        peak_lon=Decimal("22.676700"),
        seasons=["leto", "jesen"],
        start_time_of_day="rano_jutro",
        duration_min=360,
        group_size_min=2,
        group_size_max=8,
        equipment=["planinarske cipele", "štapovi"],
        image_url="https://res.cloudinary.com/demo/image/upload/sample.jpg",
    )
    data.update(overrides)
    trail = Trail(**data)
    if steps is None:
        steps = ["Babin zub – greben"]
    for i, title in enumerate(steps, start=1):
        trail.steps.append(TrailStep(position=i, title=title, description=f"Opis deonice {i}"))
    return trail

# --- Paket D: ocene, omiljene, praćenje, komentari ---
def make_rating(user, trail, value=4):
    return Rating(user=user, trail=trail, value=value)


def make_favorite(user, trail, **overrides):
    return Favorite(user=user, trail=trail, **overrides)


def make_follow(user, trail, **overrides):
    return Follow(user=user, trail=trail, **overrides)


def make_comment(user, trail, **overrides):
    data = dict(user=user, trail=trail, title="Odlična staza", body="Lepo obeležena.")
    data.update(overrides)
    return Comment(**data)


def make_hike_log(user, trail, **overrides):
    data = dict(
        user=user,
        trail=trail,
        hiked_on=date(2026, 9, 12),
        duration_min=270,
        distance_km=Decimal("12.5"),
        weather="suncano",
    )
    data.update(overrides)
    return HikeLog(**data)


def make_notification(user, trail=None, **overrides):
    data = dict(
        user=user,
        trail=trail,
        type="novi_prelazak",
        message="Novi prelazak na stazi Midžor.",
    )
    data.update(overrides)
    return Notification(**data)
