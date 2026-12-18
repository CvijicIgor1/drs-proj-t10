from app.repositories.massif_repository import MassifRepository
from tests.factories import make_massif


def test_list_all_returns_massifs_sorted_by_name(session):
    for name in ["Tara", "Kopaonik", "Zlatibor", "Golija"]:
        session.add(make_massif(name))
    session.flush()

    names = [m.name for m in MassifRepository().list_all()]

    assert names == ["Golija", "Kopaonik", "Tara", "Zlatibor"]


def test_list_all_empty(session):
    assert MassifRepository().list_all() == []


def test_get_by_name_ignores_case_and_surrounding_spaces(session):
    massif = make_massif("Stara planina")
    session.add(massif)
    session.flush()

    repo = MassifRepository()

    assert repo.get_by_name("Stara planina") is massif
    assert repo.get_by_name("  stara PLANINA ") is massif


def test_get_by_name_returns_none_for_unknown_name(session):
    session.add(make_massif("Tara"))
    session.flush()

    assert MassifRepository().get_by_name("Rtanj") is None
