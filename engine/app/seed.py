"""Probni podaci za razvoj i odbranu (komanda `flask --app app seed`).

Sve ide kroz repozitorijume, pa je ovo i primer kako se koriste. Svaki podatak
se upisuje samo ako ne postoji, zato komanda može da se pokrene više puta.
"""
from datetime import UTC, date, datetime
from decimal import Decimal

from .models import Comment, HikeLog, Massif, Notification, RoleRequest, Trail, User
from .models.enums import Difficulty, NotificationType, Season, TimeOfDay, TrailType, Weather
from .models.users import Gender, Role, RoleRequestStatus
from .repositories.comment_repository import CommentRepository
from .repositories.hike_log_repository import HikeLogRepository
from .repositories.notification_repository import NotificationRepository
from .repositories.massif_repository import MassifRepository
from .repositories.rating_repository import RatingRepository
from .repositories.role_requests import RoleRequestRepository
from .repositories.trail_repository import TrailFilters, TrailRepository
from .repositories.user_trail_link_repository import FavoriteRepository, FollowRepository
from .repositories.users import UserRepository
from .utils.db import transaction

# Fotografije su sa Wikimedia Commons, a autori i licence su u docs/baza.md. Nisu na
# našem Cloudinary nalogu, pa image_public_id ostaje prazan.
COMMONS = "https://thumb.wikimedia.org/wikipedia/commons/thumb/"

ADMIN = "admin@planinarska.test"
MILICA = "milica.autor@planinarska.test"
STEFAN = "stefan.autor@planinarska.test"
JELENA = "jelena.planinar@planinarska.test"
NIKOLA = "nikola.planinar@planinarska.test"

USERS = [
    {"email": ADMIN, "role": Role.ADMINISTRATOR, "first_name": "Ana", "last_name": "Anić",
     "gender": Gender.ZENSKI, "birth_date": date(1988, 3, 12),
     "street": "Bulevar oslobođenja", "street_number": "46"},
    {"email": MILICA, "role": Role.AUTOR, "first_name": "Milica", "last_name": "Jović",
     "gender": Gender.ZENSKI, "birth_date": date(1991, 7, 4),
     "street": "Nušićeva", "street_number": "8"},
    {"email": STEFAN, "role": Role.AUTOR, "first_name": "Stefan", "last_name": "Ilić",
     "gender": Gender.MUSKI, "birth_date": date(1985, 11, 23),
     "street": "Vojvode Stepe", "street_number": "112a"},
    {"email": JELENA, "role": Role.PLANINAR, "first_name": "Jelena", "last_name": "Savić",
     "gender": Gender.ZENSKI, "birth_date": date(1998, 1, 30),
     "street": "Cara Dušana", "street_number": "21"},
    {"email": NIKOLA, "role": Role.PLANINAR, "first_name": "Nikola", "last_name": "Pavić",
     "gender": Gender.MUSKI, "birth_date": date(1995, 9, 17),
     "street": "Kneza Miloša", "street_number": "5"},
]

TRAILS = [
    {
        "author": MILICA,
        "massif": "Stara planina",
        "image": "7/74/Mid%C5%BEor_Stara_planina.jpg/1280px-Mid%C5%BEor_Stara_planina.jpg",
        "fields": {
            "name": "Uspon na Midžor sa Babinog zuba",
            "trail_type": TrailType.USPON_NA_VRH,
            "difficulty": Difficulty.ZAHTEVNA,
            "length_km": Decimal("14.50"),
            "elevation_gain_m": 850,
            "peak_elevation_m": 2169,
            "peak_lat": Decimal("43.395800"),
            "peak_lon": Decimal("22.676700"),
            "seasons": [Season.LETO, Season.JESEN],
            "start_time_of_day": TimeOfDay.RANO_JUTRO,
            "duration_min": 390,
            "group_size_min": 2,
            "group_size_max": 8,
            "equipment": ["planinarske cipele", "štapovi", "vetrovka", "voda 2 l"],
            "is_marked": True,
            "has_mountain_hut": True,
        },
        "steps": [
            {"title": "Babin zub – Žarkova čuka",
             "description": "Markiranom stazom od planinarskog doma kroz kleku do grebena."},
            {"title": "Žarkova čuka – podnožje Midžora",
             "description": "Otvorenim grebenom. Po magli se držati markacije."},
            {"title": "Podnožje – vrh Midžor",
             "description": "Završni strmiji uspon do najvišeg vrha Stare planine."},
        ],
    },
    {
        "author": MILICA,
        "massif": "Fruška gora",
        "image": "e/e9/Brdo_izmedju_Glavice_i_Bukovca_3.jpg/"
                 "1280px-Brdo_izmedju_Glavice_i_Bukovca_3.jpg",
        "fields": {
            "name": "Kružna staza preko Crvenog čota",
            "trail_type": TrailType.KRUZNA,
            "difficulty": Difficulty.LAKA,
            "length_km": Decimal("8.20"),
            "elevation_gain_m": 260,
            "peak_elevation_m": 539,
            "peak_lat": Decimal("45.151100"),
            "peak_lon": Decimal("19.712800"),
            "seasons": [Season.PROLECE, Season.LETO, Season.JESEN, Season.ZIMA],
            "start_time_of_day": TimeOfDay.PREPODNE,
            "duration_min": 150,
            "group_size_min": 1,
            "group_size_max": 20,
            "equipment": ["udobna obuća", "voda 1 l"],
            "is_marked": True,
            "has_water_source": True,
            "is_kid_friendly": True,
            "pets_allowed": True,
        },
        "steps": [
            {"title": "Kroz šumu do Crvenog čota",
             "description": "Blag uspon širokom šumskom stazom do najvišeg vrha Fruške gore."},
            {"title": "Povratak preko izvora",
             "description": "Silazak drugom stranom, sa odmorom pored izvora."},
        ],
    },
    {
        "author": STEFAN,
        "massif": "Rtanj",
        "image": "7/79/Rtanj_sa_Tupiznice.jpg/1280px-Rtanj_sa_Tupiznice.jpg",
        "fields": {
            "name": "Grebenom Rtnja do Šiljka",
            "trail_type": TrailType.GREBENSKA,
            "difficulty": Difficulty.SREDNJA,
            "length_km": Decimal("11.00"),
            "elevation_gain_m": 920,
            "peak_elevation_m": 1565,
            "peak_lat": Decimal("43.776100"),
            "peak_lon": Decimal("21.893300"),
            "seasons": [Season.PROLECE, Season.JESEN],
            "start_time_of_day": TimeOfDay.RANO_JUTRO,
            "duration_min": 330,
            "group_size_min": 2,
            "group_size_max": 12,
            "equipment": ["planinarske cipele", "kapa", "voda 3 l"],
            "is_marked": True,
            "pets_allowed": True,
        },
        "steps": [
            {"title": "Selo Rtanj – ivica šume",
             "description": "Šumskim putem do izlaska na livade. Usput nema vode."},
            {"title": "Grebenom do Šiljka",
             "description": "Serpentinama na greben, pa do ostataka kapele na vrhu."},
        ],
    },
]

MIDZOR, CRVENI_COT, SILJAK = (trail["fields"]["name"] for trail in TRAILS)

# Autor ne ocenjuje svoju stazu (#37)
RATINGS = [
    (JELENA, MIDZOR, 5), (NIKOLA, MIDZOR, 4), (STEFAN, MIDZOR, 5),
    (JELENA, CRVENI_COT, 4), (NIKOLA, CRVENI_COT, 3),
    (MILICA, SILJAK, 4),
]
FAVORITES = [
    (JELENA, MIDZOR), (NIKOLA, MIDZOR), (JELENA, CRVENI_COT), (MILICA, SILJAK),
]
FOLLOWS = [(JELENA, MIDZOR), (NIKOLA, MIDZOR), (NIKOLA, SILJAK)]
COMMENTS = [
    (JELENA, MIDZOR, "Pogled koji vredi truda",
     "Krenuli smo u šest i na vrhu bili pre podneva. Na grebenu je duvalo, ponesite vetrovku."),
    (NIKOLA, MIDZOR, "Dobro markirana staza",
     "Markacija je sveža celim putem, samo je poslednji uspon strm."),
    (NIKOLA, CRVENI_COT, "Lepo za vikend", "Išli smo sa decom i psom, bez ikakvih problema."),
    (MILICA, SILJAK, "Ponesite dovoljno vode", "Na stazi nema izvora, a na grebenu nema hlada."),
]


# Dnevnik prelazaka (#42): (ko, staza, datum, trajanje u minutima, km, vreme)
# - Rekord Midžora je Nikolin (340 min), a Jelena je Midžor prešla dva puta.
# - Na Crvenom čotu Nikola i Milica imaju isto vreme, pa je rekord Miličin (raniji datum).
# - Stefan je objavio Šiljak (1565 m), a najviši osvojeni vrh mu je tuđi Midžor (2169 m).
# - Najposećeniji masiv je Stara planina (4 prelaska).
HIKE_LOGS = [
    (JELENA, MIDZOR, date(2026, 8, 14), 375, "14.50", Weather.SUNCANO),
    (JELENA, MIDZOR, date(2026, 10, 11), 350, "14.50", Weather.MAGLA),
    (NIKOLA, MIDZOR, date(2026, 9, 6), 340, "14.50", Weather.OBLACNO),
    (STEFAN, MIDZOR, date(2026, 7, 19), 360, "14.80", Weather.SUNCANO),
    (JELENA, CRVENI_COT, date(2026, 5, 10), 160, "8.20", Weather.KISA),
    (NIKOLA, CRVENI_COT, date(2026, 10, 3), 150, "8.20", Weather.MAGLA),
    (MILICA, CRVENI_COT, date(2026, 4, 20), 150, "8.00", Weather.SUNCANO),
    (MILICA, SILJAK, date(2026, 6, 21), 320, "11.00", Weather.SUNCANO),
    (NIKOLA, SILJAK, date(2026, 9, 27), 345, "11.00", Weather.OBLACNO),
    (JELENA, SILJAK, date(2026, 11, 15), 380, "11.20", Weather.SNEG),
]

# Obaveštenja pratiocima staza (#20 i #29 ih prave same): (kome, staza, tip, poruka, pročitano)
NOTIFICATIONS = [
    (JELENA, MIDZOR, NotificationType.NOVI_PRELAZAK,
     f"Nikola Pavić je zabeležio prelazak staze „{MIDZOR}“ za 5 h 40 min.", False),
    (NIKOLA, MIDZOR, NotificationType.NOVI_PRELAZAK,
     f"Jelena Savić je zabeležila prelazak staze „{MIDZOR}“ za 5 h 50 min.", False),
    (NIKOLA, SILJAK, NotificationType.NEVREME,
     f"Upozorenje o nevremenu na stazi „{SILJAK}“: udari vetra do 70 km/h.", True),
]


def seed_database(password):
    """Upisuje sve probne podatke u jednoj transakciji: ili sve ili ništa."""
    with transaction():
        users = _add_users(password)
        _add_role_requests(users)
        trails = _add_trails(users)
        _add_interactions(users, trails)
        _add_hike_logs(users, trails)
        _add_notifications(users, trails)


def _add_users(password):
    repo = UserRepository()
    users = {}
    for data in USERS:
        user = repo.get_by_email(data["email"])
        if user is None:
            user = User(country="Srbija", **data)
            user.set_password(password)
            repo.add(user)
        users[data["email"]] = user
    return users


def _add_role_requests(users):
    """Jelenin zahtev čeka odluku, a Nikolin je odbijen."""
    repo = RoleRequestRepository()
    if not repo.list_for_user(users[JELENA].id):
        repo.add(RoleRequest(user_id=users[JELENA].id))
    if not repo.list_for_user(users[NIKOLA].id):
        repo.add(RoleRequest(
            user_id=users[NIKOLA].id,
            status=RoleRequestStatus.ODBIJEN,
            rejection_reason="Potrebno je više zabeleženih prelazaka.",
            decided_by=users[ADMIN].id,
            decided_at=datetime.now(UTC),
        ))


def _add_trails(users):
    massifs, repo = MassifRepository(), TrailRepository()
    trails = {}
    for data in TRAILS:
        name, author = data["fields"]["name"], users[data["author"]]
        found = repo.search(TrailFilters(q=name, author_id=author.id)).items
        trail = next((t for t in found if t.name == name), None)
        if trail is None:
            # Masive upisuje početna migracija, a ovo je za slučaj da je neki obrisan
            massif = massifs.get_by_name(data["massif"]) or massifs.add(
                Massif(name=data["massif"])
            )
            trail = repo.add(Trail(
                author=author, massif=massif, image_url=COMMONS + data["image"],
                **data["fields"],
            ))
            repo.replace_steps(trail, data["steps"])
        trails[name] = trail
    return trails


def _add_interactions(users, trails):
    ratings, comments = RatingRepository(), CommentRepository()
    favorites, follows = FavoriteRepository(), FollowRepository()

    for email, name, value in RATINGS:
        user_id, trail_id = users[email].id, trails[name].id
        # Ocena koju je neko u međuvremenu promenio u aplikaciji ostaje
        if ratings.get_for_user(user_id, trail_id) is None:
            ratings.upsert(user_id, trail_id, value)

    for email, name in FAVORITES:
        favorites.link(users[email].id, trails[name].id)
    for email, name in FOLLOWS:
        follows.link(users[email].id, trails[name].id)

    for email, name, title, body in COMMENTS:
        user, trail = users[email], trails[name]
        existing = comments.list_for_trail(trail.id, per_page=100).items
        if not any(c.user_id == user.id and c.title == title for c in existing):
            comments.add(Comment(user=user, trail=trail, title=title, body=body))


def _add_hike_logs(users, trails):
    repo = HikeLogRepository()
    for email, name, hiked_on, duration_min, distance_km, weather in HIKE_LOGS:
        user, trail = users[email], trails[name]
        existing = repo.list_for_user(user.id, per_page=100).items
        if not any(log.trail_id == trail.id and log.hiked_on == hiked_on for log in existing):
            repo.add(HikeLog(
                user=user, trail=trail, hiked_on=hiked_on, duration_min=duration_min,
                distance_km=Decimal(distance_km), weather=weather,
            ))


def _add_notifications(users, trails):
    repo = NotificationRepository()
    for email, name, type, message, is_read in NOTIFICATIONS:
        user = users[email]
        existing = repo.list_for_user(user.id, per_page=100).items
        if not any(n.message == message for n in existing):
            repo.add(Notification(
                user=user, trail=trails[name], type=type, message=message, is_read=is_read,
            ))


def report_lines():
    """Rezultati nekoliko upita, da se vidi da repozitorijumi rade."""
    users, role_requests = UserRepository(), RoleRequestRepository()
    trails, ratings = TrailRepository(), RatingRepository()
    favorites, follows = FavoriteRepository(), FollowRepository()
    comments = CommentRepository()

    yield "Korisnici po ulogama:"
    for role, total in users.count_by_role().items():
        yield f"  {role.value}: {total}"
    pending = role_requests.list_by_status(RoleRequestStatus.NA_CEKANJU).total
    yield f"Zahtevi za ulogu na čekanju: {pending}"

    found = trails.search(sort="name")
    ids = [trail.id for trail in found.items]
    stats, favorite_counts = ratings.stats_for_trails(ids), favorites.counts_for_trails(ids)
    yield f"Staze po nazivu (ukupno {found.total}):"
    for trail in found.items:
        rating = stats[trail.id]
        yield (
            f"  {trail.name} ({trail.massif.name}): "
            f"ocena {_average(rating['average'])} od {rating['count']} ocena, "
            f"omiljena {favorite_counts[trail.id]}, "
            f"prati {len(follows.follower_ids(trail.id))}, "
            f"komentara {comments.list_for_trail(trail.id).total}"
        )

    easy = trails.search(TrailFilters(difficulty=Difficulty.LAKA))
    yield f"Pretraga „laka“: {', '.join(t.name for t in easy.items) or 'nema rezultata'}"

    yield "Prosečna ocena autora:"
    for author in users.search(role=Role.AUTOR).items:
        average = _average(ratings.average_for_author(author.id))
        yield f"  {author.first_name} {author.last_name}: {average}"

    logs, notifications = HikeLogRepository(), NotificationRepository()
    yield "Rekordi staza:"
    for trail in found.items:
        record = logs.record_for_trail(trail.id)
        total = logs.list_for_trail(trail.id).total
        if record is None:
            yield f"  {trail.name}: nema prelazaka"
        else:
            yield (
                f"  {trail.name}: {_duration(record.duration_min)} "
                f"({record.user.first_name}, {record.hiked_on:%d.%m.%Y.}), prelazaka {total}"
            )

    yield "Najviši osvojeni vrh:"
    for user in users.search(per_page=100).items:
        peak = logs.highest_peak_for_user(user.id)
        if peak is not None:
            yield f"  {user.first_name}: {peak.name} ({peak.peak_elevation_m} m)"

    visited = logs.most_visited_massif()
    if visited is not None:
        massif, visits = visited
        yield f"Najposećeniji masiv: {massif.name}, prelazaka {visits}"

    yield "Nepročitana obaveštenja:"
    for user in users.search(per_page=100).items:
        unread = notifications.unread_count(user.id)
        if unread:
            yield f"  {user.first_name}: {unread}"


def _duration(minutes):
    return f"{minutes // 60} h {minutes % 60} min"


def _average(value):
    return "nema" if value is None else f"{value:.2f}"
