"""Komanda `flask --app app seed` (#44)."""
from sqlalchemy import func, select

from app.cli import seed_command
from app.extensions import db
from app.repositories.rating_repository import RatingRepository
from app.repositories.trail_repository import TrailRepository
from app.repositories.users import UserRepository
from app.seed import JELENA, MIDZOR
from app.utils.db import transaction

TABLES = {
    "users", "role_requests", "massifs", "trails", "trail_steps",
    "ratings", "favorites", "follows", "comments", "hike_logs", "notifications",
}


def run_seed(app, *args):
    result = app.test_cli_runner().invoke(seed_command, args)
    assert result.exit_code == 0, result.output
    return result.output


def row_counts(session):
    return {
        name: session.execute(
            select(func.count()).select_from(db.metadata.tables[name])
        ).scalar_one()
        for name in TABLES
    }


def test_seed_fills_all_tables_and_prints_results(app, session):
    output = run_seed(app)

    counts = row_counts(session)
    assert all(counts.values()), counts
    assert (counts["users"], counts["trails"], counts["role_requests"]) == (5, 3, 2)
    assert "administrator: 1" in output
    assert "ocena 4.67 od 3 ocena, omiljena 2, prati 2, komentara 2" in output
    assert "Pretraga „laka“: Kružna staza preko Crvenog čota" in output
    assert "Milica Jović: 4.20" in output


def test_seed_fills_journal_and_notifications(app, session):
    output = run_seed(app)

    counts = row_counts(session)
    assert (counts["hike_logs"], counts["notifications"]) == (10, 3)
    # Rekord: najkraće vreme, a pri istom vremenu raniji datum (Crveni čot)
    assert "Uspon na Midžor sa Babinog zuba: 5 h 40 min (Nikola, 06.09.2026.), prelazaka 4" in output
    assert "Kružna staza preko Crvenog čota: 2 h 30 min (Milica, 20.04.2026.), prelazaka 3" in output
    # Najviši vrh se računa iz dnevnika: Stefan je objavio Šiljak, a prešao Midžor
    assert "Stefan: Uspon na Midžor sa Babinog zuba (2169 m)" in output
    assert "Milica: Grebenom Rtnja do Šiljka (1565 m)" in output
    assert "Najposećeniji masiv: Stara planina, prelazaka 4" in output
    assert "Jelena: 1" in output and "Nikola: 1" in output


def test_seed_can_be_repeated_without_duplicates(app, session):
    first_output = run_seed(app)
    counts = row_counts(session)

    assert run_seed(app) == first_output
    assert row_counts(session) == counts


def test_repeated_seed_keeps_changed_rating_and_password(app, session):
    run_seed(app)
    user = UserRepository().get_by_email(JELENA)
    trail = next(t for t in TrailRepository().search().items if t.name == MIDZOR)
    with transaction():
        RatingRepository().upsert(user.id, trail.id, 1)

    run_seed(app, "--password", "DrugaLozinka1")

    assert RatingRepository().get_for_user(user.id, trail.id).value == 1
    assert UserRepository().get_by_email(JELENA).check_password("Lozinka123")
