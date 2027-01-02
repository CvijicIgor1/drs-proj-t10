"""HikeLogRepository (#42): liste, rekord, najviši vrh i najposećeniji masiv."""
from datetime import date

import pytest

from app.repositories.hike_log_repository import HikeLogRepository
from tests.factories import make_hike_log, make_massif, make_trail, make_user
from tests.query_count import count_queries


@pytest.fixture
def repo(session):
    return HikeLogRepository()


@pytest.fixture
def people(session):
    users = {
        "autor": make_user(role="autor", first_name="Milica"),
        "drugi_autor": make_user(role="autor", first_name="Stefan"),
        "jelena": make_user(first_name="Jelena"),
        "nikola": make_user(first_name="Nikola"),
    }
    session.add_all(users.values())
    session.flush()
    return users


@pytest.fixture
def massifs(session):
    found = {name: make_massif(name) for name in ("Stara planina", "Tara", "Rtanj")}
    session.add_all(found.values())
    session.flush()
    return found


@pytest.fixture
def trails(session, people, massifs):
    found = {
        "midzor": make_trail(people["autor"], massifs["Stara planina"], name="Midžor", peak_elevation_m=2169),
        "tara": make_trail(people["autor"], massifs["Tara"], name="Banjska stena", peak_elevation_m=1065),
        "rtanj": make_trail(people["drugi_autor"], massifs["Rtanj"], name="Šiljak", peak_elevation_m=1565),
    }
    session.add_all(found.values())
    session.flush()
    return found


def _log(session, user, trail, **overrides):
    log = make_hike_log(user, trail, **overrides)
    session.add(log)
    session.flush()
    return log


# --- liste ---

def test_list_for_trail_newest_first_with_pagination(session, repo, people, trails):
    older = _log(session, people["jelena"], trails["midzor"], hiked_on=date(2026, 6, 1))
    newer = _log(session, people["nikola"], trails["midzor"], hiked_on=date(2026, 8, 1))
    same_day = _log(session, people["jelena"], trails["midzor"], hiked_on=date(2026, 8, 1))
    _log(session, people["jelena"], trails["tara"])

    page = repo.list_for_trail(trails["midzor"].id, page=1, per_page=2)
    assert [log.id for log in page.items] == [same_day.id, newer.id]
    assert page.total == 3

    second = repo.list_for_trail(trails["midzor"].id, page=2, per_page=2)
    assert [log.id for log in second.items] == [older.id]


def test_list_for_trail_loads_users_in_same_query(session, repo, people, trails):
    for user in ("jelena", "nikola", "autor"):
        _log(session, people[user], trails["midzor"])
    trail_id = trails["midzor"].id
    session.expire_all()

    def load_and_touch():
        page = repo.list_for_trail(trail_id)
        assert {log.user.first_name for log in page.items} == {"Jelena", "Nikola", "Milica"}

    assert count_queries(load_and_touch) == 2  # broj i strana


def test_list_for_user_only_own_logs_with_trails(session, repo, people, trails):
    mine = [
        _log(session, people["jelena"], trails["tara"], hiked_on=date(2026, 5, 1)),
        _log(session, people["jelena"], trails["rtanj"], hiked_on=date(2026, 7, 1)),
    ]
    _log(session, people["nikola"], trails["tara"])
    user_id = people["jelena"].id
    session.expire_all()

    def load_and_touch():
        page = repo.list_for_user(user_id)
        assert [log.trail.name for log in page.items] == ["Šiljak", "Banjska stena"]
        assert page.total == 2

    assert count_queries(load_and_touch) == 2
    assert {log.id for log in repo.list_for_user(people["jelena"].id).items} == {log.id for log in mine}


def test_lists_are_empty_without_logs(repo, people, trails):
    assert repo.list_for_trail(trails["midzor"].id).items == []
    assert repo.list_for_user(people["jelena"].id).total == 0


# --- rekord ---

def test_record_is_fastest_log(session, repo, people, trails):
    _log(session, people["jelena"], trails["midzor"], duration_min=300)
    fastest = _log(session, people["nikola"], trails["midzor"], duration_min=240)
    _log(session, people["autor"], trails["midzor"], duration_min=280)
    _log(session, people["jelena"], trails["tara"], duration_min=60)  # druga staza

    record = repo.record_for_trail(trails["midzor"].id)
    assert record.id == fastest.id
    assert record.user.first_name == "Nikola"


def test_record_with_same_time_prefers_earlier_date(session, repo, people, trails):
    _log(session, people["jelena"], trails["midzor"], duration_min=240, hiked_on=date(2026, 9, 1))
    earlier = _log(session, people["nikola"], trails["midzor"], duration_min=240, hiked_on=date(2026, 7, 1))

    assert repo.record_for_trail(trails["midzor"].id).id == earlier.id


def test_record_with_same_time_and_date_prefers_first_log(session, repo, people, trails):
    first = _log(session, people["jelena"], trails["midzor"], duration_min=240)
    _log(session, people["nikola"], trails["midzor"], duration_min=240)

    assert repo.record_for_trail(trails["midzor"].id).id == first.id


def test_record_changes_after_faster_log_is_added_and_deleted(session, repo, people, trails):
    slow = _log(session, people["jelena"], trails["midzor"], duration_min=300)
    fast = _log(session, people["nikola"], trails["midzor"], duration_min=200)
    assert repo.record_for_trail(trails["midzor"].id).id == fast.id

    repo.delete(fast)
    assert repo.record_for_trail(trails["midzor"].id).id == slow.id


def test_record_follows_edited_duration(session, repo, people, trails):
    first = _log(session, people["jelena"], trails["midzor"], duration_min=300)
    second = _log(session, people["nikola"], trails["midzor"], duration_min=250)

    first.duration_min = 200
    session.flush()

    assert repo.record_for_trail(trails["midzor"].id).id == first.id
    assert second.id != first.id


def test_trail_without_logs_has_no_record(repo, trails):
    assert repo.record_for_trail(trails["midzor"].id) is None


# --- najviši vrh ---

def test_highest_peak_counts_logged_trails_including_other_authors(session, repo, people, trails):
    # Autor je objavio Midžor (2169 m), ali je zabeležio samo Taru i tuđi Rtanj.
    _log(session, people["autor"], trails["tara"])
    _log(session, people["autor"], trails["rtanj"])

    peak = repo.highest_peak_for_user(people["autor"].id)
    assert peak.name == "Šiljak"
    assert peak.peak_elevation_m == 1565


def test_highest_peak_ignores_other_users_logs(session, repo, people, trails):
    _log(session, people["jelena"], trails["tara"])
    _log(session, people["nikola"], trails["midzor"])

    assert repo.highest_peak_for_user(people["jelena"].id).name == "Banjska stena"


def test_highest_peak_with_many_logs_of_same_trail(session, repo, people, trails):
    _log(session, people["jelena"], trails["midzor"])
    _log(session, people["jelena"], trails["midzor"])

    assert repo.highest_peak_for_user(people["jelena"].id).name == "Midžor"


def test_highest_peak_same_elevation_prefers_smaller_trail_id(session, repo, people, trails):
    trails["rtanj"].peak_elevation_m = trails["midzor"].peak_elevation_m
    session.flush()
    _log(session, people["jelena"], trails["rtanj"])
    _log(session, people["jelena"], trails["midzor"])

    expected = min(trails["midzor"].id, trails["rtanj"].id)
    assert repo.highest_peak_for_user(people["jelena"].id).id == expected


def test_user_without_logs_has_no_highest_peak(repo, people, trails):
    assert repo.highest_peak_for_user(people["autor"].id) is None


# --- najposećeniji masiv ---

def test_most_visited_massif_counts_logs(session, repo, people, trails, massifs):
    _log(session, people["jelena"], trails["tara"])
    _log(session, people["nikola"], trails["tara"])
    _log(session, people["jelena"], trails["midzor"])

    massif, visits = repo.most_visited_massif()
    assert massif.name == "Tara"
    assert visits == 2


def test_most_visited_massif_tie_is_decided_by_name(session, repo, people, trails):
    _log(session, people["jelena"], trails["tara"])
    _log(session, people["jelena"], trails["rtanj"])
    _log(session, people["jelena"], trails["midzor"])

    massif, visits = repo.most_visited_massif()
    assert massif.name == "Rtanj"  # Rtanj < Stara planina < Tara
    assert visits == 1


def test_most_visited_massif_without_logs_is_none(repo, trails):
    assert repo.most_visited_massif() is None


# --- slike ---

def test_image_public_ids_for_trail(session, repo, people, trails):
    _log(session, people["jelena"], trails["midzor"], image_public_id="logs/1")
    _log(session, people["nikola"], trails["midzor"])
    _log(session, people["nikola"], trails["tara"], image_public_id="logs/2")

    assert repo.image_public_ids_for_trail(trails["midzor"].id) == ["logs/1"]


def test_image_public_ids_for_user_include_logs_on_own_trails(session, repo, people, trails):
    _log(session, people["autor"], trails["rtanj"], image_public_id="logs/own")
    _log(session, people["jelena"], trails["midzor"], image_public_id="logs/on-own-trail")
    _log(session, people["jelena"], trails["rtanj"], image_public_id="logs/other")

    assert sorted(repo.image_public_ids_for_user(people["autor"].id)) == [
        "logs/on-own-trail", "logs/own",
    ]
