from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from sqlalchemy import event, func, select

from app.extensions import db
from app.models import TrailStep
from app.repositories.trail_repository import TrailFilters, TrailRepository
from tests.factories import make_massif, make_trail, make_user


@pytest.fixture
def repo(session):
    return TrailRepository()


@pytest.fixture
def authors(session):
    first = make_user(email="autor1@test.rs")
    second = make_user(email="autor2@test.rs")
    session.add_all([first, second])
    session.flush()
    return first, second


@pytest.fixture
def massifs(session):
    stara, tara = make_massif("Stara planina"), make_massif("Tara")
    session.add_all([stara, tara])
    session.flush()
    return stara, tara


@pytest.fixture
def sample(session, authors, massifs):
    """Pet staza sa različitim vrednostima svakog filtera."""
    a1, a2 = authors
    stara, tara = massifs
    trails = [
        make_trail(a1, stara, name="Midžor sa Babinog zuba", difficulty="zahtevna",
                   trail_type="uspon_na_vrh", length_km=Decimal("14.5")),
        make_trail(a1, stara, name="Kroz kanjon Temštice", difficulty="laka",
                   trail_type="uz_reku", length_km=Decimal("8")),
        make_trail(a2, tara, name="Banjska stena", difficulty="laka",
                   trail_type="kruzna", length_km=Decimal("6.2")),
        make_trail(a2, tara, name="Zaovine – greben", difficulty="srednja",
                   trail_type="grebenska", length_km=Decimal("12")),
        make_trail(a2, stara, name="Tri čuke", difficulty="srednja",
                   trail_type="uspon_na_vrh", length_km=Decimal("10")),
    ]
    session.add_all(trails)
    session.flush()
    return trails


def _names(page):
    return [t.name for t in page.items]


# --- get_details ---

def test_get_details_loads_author_massif_and_ordered_steps(session, repo, authors, massifs):
    trail = make_trail(authors[0], massifs[0], steps=[])
    trail.steps.extend([
        TrailStep(position=3, title="Vrh", description="..."),
        TrailStep(position=1, title="Polazak", description="..."),
        TrailStep(position=2, title="Greben", description="..."),
    ])
    session.add(trail)
    session.flush()
    session.expire_all()

    found = repo.get_details(trail.id)

    assert found.id == trail.id
    assert found.author.id == authors[0].id
    assert found.massif.name == "Stara planina"
    assert [s.position for s in found.steps] == [1, 2, 3]
    assert [s.title for s in found.steps] == ["Polazak", "Greben", "Vrh"]


def test_get_details_returns_none_for_missing_trail(repo):
    assert repo.get_details(999_999) is None


# --- search: filteri ---

def test_search_without_filters_returns_all(repo, sample):
    page = repo.search()

    assert page.total == 5
    assert len(page.items) == 5


def test_search_by_name_is_partial_and_case_insensitive(repo, sample):
    assert _names(repo.search(TrailFilters(q="KANJON"))) == ["Kroz kanjon Temštice"]


def test_search_name_treats_percent_as_text(repo, sample):
    assert repo.search(TrailFilters(q="%")).total == 0


def test_search_blank_name_is_ignored(repo, sample):
    assert repo.search(TrailFilters(q="   ")).total == 5


def test_search_by_massif(repo, sample, massifs):
    page = repo.search(TrailFilters(massif_id=massifs[1].id))

    assert page.total == 2
    assert {t.massif.name for t in page.items} == {"Tara"}


def test_search_by_difficulty(repo, sample):
    assert repo.search(TrailFilters(difficulty="laka")).total == 2


def test_search_by_type(repo, sample):
    assert repo.search(TrailFilters(trail_type="uspon_na_vrh")).total == 2


def test_search_by_author(repo, sample, authors):
    assert repo.search(TrailFilters(author_id=authors[0].id)).total == 2


def test_search_combined_filters_and_total(repo, sample, authors, massifs):
    filters = TrailFilters(author_id=authors[1].id, massif_id=massifs[0].id,
                           difficulty="srednja", trail_type="uspon_na_vrh")

    page = repo.search(filters)

    assert page.total == 1
    assert _names(page) == ["Tri čuke"]


def test_search_total_counts_all_matches_not_only_current_page(repo, sample):
    page = repo.search(TrailFilters(massif_id=None, difficulty="laka"), per_page=1)

    assert page.total == 2
    assert len(page.items) == 1


# --- search: sortiranje i strane ---

def test_search_sort_by_name(repo, sample):
    names = _names(repo.search(sort="name"))

    assert names == sorted(names)


def test_search_sort_by_length(repo, sample):
    lengths = [t.length_km for t in repo.search(sort="length").items]

    assert lengths == sorted(lengths)


def test_search_sort_newest_first(session, repo, authors, massifs):
    now = datetime.now(timezone.utc)
    old = make_trail(authors[0], massifs[0], name="Stara", created_at=now - timedelta(days=2))
    new = make_trail(authors[0], massifs[0], name="Nova", created_at=now)
    session.add_all([old, new])
    session.flush()

    assert _names(repo.search(sort="newest")) == ["Nova", "Stara"]


def test_search_rejects_unknown_sort(repo):
    with pytest.raises(ValueError):
        repo.search(sort="rating")


def test_search_pages_do_not_repeat_trails_with_equal_values(session, repo, authors, massifs):
    # Sve staze imaju istu dužinu, pa redosled određuje samo id
    session.add_all([make_trail(authors[0], massifs[0], name=f"S{i}") for i in range(7)])
    session.flush()

    seen = []
    for page_number in (1, 2, 3):
        seen += [t.id for t in repo.search(sort="length", page=page_number, per_page=3).items]

    assert len(seen) == 7
    assert len(set(seen)) == 7


# --- search: broj upita ---

def _count_queries(callback):
    statements = []

    def before_execute(conn, cursor, statement, *args):
        statements.append(statement)

    event.listen(db.engine, "before_cursor_execute", before_execute)
    try:
        callback()
    finally:
        event.remove(db.engine, "before_cursor_execute", before_execute)
    return len(statements)


def _search_and_touch_relations(repo, session):
    session.expire_all()
    for trail in repo.search(per_page=50).items:
        _ = trail.author.id, trail.massif.name


@pytest.mark.parametrize("count", [2, 20])
def test_search_query_count_does_not_grow_with_number_of_trails(session, repo, authors, massifs, count):
    session.add_all([
        make_trail(authors[i % 2], massifs[i % 2], name=f"Staza {i}") for i in range(count)
    ])
    session.flush()

    # jedan upit za ukupan broj i jedan za stranu, sa autorom i masivom
    assert _count_queries(lambda: _search_and_touch_relations(repo, session)) == 2


# --- replace_steps ---

def _steps(*titles):
    return [{"title": t, "description": f"opis {t}"} for t in titles]


@pytest.mark.parametrize("new_titles", [
    ("A", "B", "C", "D", "E"),   # više deonica
    ("A",),                      # manje deonica
    ("X", "Y", "Z"),             # isti broj
])
def test_replace_steps(session, repo, authors, massifs, new_titles):
    trail = make_trail(authors[0], massifs[0], steps=["Prva", "Druga", "Treća"])
    session.add(trail)
    session.flush()

    repo.replace_steps(trail, _steps(*new_titles))
    session.expire_all()

    stored = repo.get_details(trail.id).steps
    assert [s.title for s in stored] == list(new_titles)
    assert [s.position for s in stored] == list(range(1, len(new_titles) + 1))
    total = session.execute(select(func.count()).select_from(TrailStep)).scalar_one()
    assert total == len(new_titles)


# --- brisanje ---

def test_delete_trail_deletes_its_steps(session, repo, authors, massifs):
    trail = make_trail(authors[0], massifs[0], steps=["Prva", "Druga"])
    session.add(trail)
    session.flush()

    repo.delete(trail)

    assert session.execute(select(func.count()).select_from(TrailStep)).scalar_one() == 0
