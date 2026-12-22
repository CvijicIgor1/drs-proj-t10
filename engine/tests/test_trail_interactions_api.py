"""Ocene, omiljene staze i praćenje (#16)."""
from unittest.mock import Mock

import pytest
from flask_jwt_extended import create_access_token

from app.models import Favorite, Follow, Rating, Trail
from app.utils import auth as auth_utils
from tests.factories import make_massif, make_rating, make_trail, make_user


# --- priprema ---

@pytest.fixture
def people(session):
    users = {
        "autor": make_user(email="autor@test.rs", role="autor"),
        "drugi_autor": make_user(email="drugi@test.rs", role="autor"),
        "planinar": make_user(email="planinar@test.rs", role="planinar"),
        "planinar2": make_user(email="planinar2@test.rs", role="planinar"),
        "admin": make_user(email="admin@test.rs", role="administrator"),
    }
    session.add_all(users.values())
    session.commit()  # flush nije dovoljan: Flask posle zahteva zatvara sesiju
    return users


@pytest.fixture
def trails(session, people):
    massif = make_massif("Stara planina")
    midzor = make_trail(people["autor"], massif, name="Midžor")
    babin_zub = make_trail(people["autor"], massif, name="Babin zub")
    session.add_all([midzor, babin_zub])
    session.commit()
    return {"midzor": midzor.id, "babin_zub": babin_zub.id}


@pytest.fixture
def api(app, session, people, monkeypatch):
    # Nijedan token nije na crnoj listi, pa testovima ne treba Redis
    monkeypatch.setattr(auth_utils, "redis_client", Mock(exists=Mock(return_value=0)))
    client = app.test_client()
    ids = {key: user.id for key, user in people.items()}

    def call(method, url, who=None, **kwargs):
        headers = kwargs.pop("headers", {})
        if who:
            headers["Authorization"] = f"Bearer {create_access_token(identity=str(ids[who]))}"
        return client.open(url, method=method, headers=headers, **kwargs)

    return call


def rate(api, trail_id, value, who="planinar"):
    return api("PUT", f"/api/trails/{trail_id}/rating", who=who, json={"value": value})


# --- ocena ---

def test_rating_returns_new_average(api, trails):
    response = rate(api, trails["midzor"], 4)

    assert response.status_code == 200
    assert response.get_json() == {"rating": 4, "rating_avg": 4.0, "rating_count": 1}


@pytest.mark.parametrize("value", [0, 6, 3.5, "4", None, True])
def test_invalid_rating_returns_422(api, trails, value):
    response = rate(api, trails["midzor"], value)

    assert response.status_code == 422
    assert "value" in response.get_json()["error"]["fields"]


def test_missing_rating_value_returns_422(api, trails):
    response = api("PUT", f"/api/trails/{trails['midzor']}/rating", who="planinar", json={})

    assert response.status_code == 422
    assert "value" in response.get_json()["error"]["fields"]


def test_second_rating_replaces_first(api, trails, session):
    rate(api, trails["midzor"], 2)
    response = rate(api, trails["midzor"], 5)

    assert response.get_json() == {"rating": 5, "rating_avg": 5.0, "rating_count": 1}
    assert session.query(Rating).filter_by(trail_id=trails["midzor"]).count() == 1


def test_average_is_correct_after_adding_and_changing(api, trails):
    rate(api, trails["midzor"], 5, who="planinar")
    rate(api, trails["midzor"], 4, who="planinar2")
    assert rate(api, trails["midzor"], 2, who="drugi_autor").get_json()["rating_avg"] == 3.67

    response = rate(api, trails["midzor"], 1, who="planinar")

    assert response.get_json() == {"rating": 1, "rating_avg": 2.33, "rating_count": 3}
    trail = api("GET", f"/api/trails/{trails['midzor']}", who="planinar").get_json()
    assert (trail["rating_avg"], trail["rating_count"]) == (2.33, 3)


def test_author_cannot_rate_own_trail(api, trails, session):
    response = rate(api, trails["midzor"], 5, who="autor")

    assert response.status_code == 403
    assert response.get_json()["error"]["message"] == "Ne možete da ocenite svoju stazu."
    assert session.query(Rating).count() == 0


def test_author_gets_403_even_with_invalid_value(api, trails):
    assert rate(api, trails["midzor"], 9, who="autor").status_code == 403


def test_other_author_can_rate(api, trails):
    assert rate(api, trails["midzor"], 3, who="drugi_autor").status_code == 200


def test_rating_missing_trail_returns_404(api, trails):
    assert rate(api, 999999, 4).status_code == 404


def test_rating_requires_json_body(api, trails):
    response = api(
        "PUT", f"/api/trails/{trails['midzor']}/rating", who="planinar",
        data="value=4", content_type="text/plain",
    )
    assert response.status_code == 415


# --- omiljene i praćenje ---

@pytest.mark.parametrize("kind, model, count_key", [
    ("favorite", Favorite, "favorites_count"),
    ("follow", Follow, None),
])
def test_link_can_be_repeated_without_duplicates(api, trails, session, kind, model, count_key):
    url = f"/api/trails/{trails['midzor']}/{kind}"
    state_key = "is_favorite" if kind == "favorite" else "is_following"

    first = api("PUT", url, who="planinar")
    second = api("PUT", url, who="planinar")

    assert first.status_code == second.status_code == 200
    assert second.get_json()[state_key] is True
    if count_key:
        assert second.get_json()[count_key] == 1
    assert session.query(model).count() == 1

    removed = api("DELETE", url, who="planinar")
    removed_again = api("DELETE", url, who="planinar")

    assert removed.status_code == removed_again.status_code == 200
    assert removed_again.get_json()[state_key] is False
    if count_key:
        assert removed_again.get_json()[count_key] == 0
    assert session.query(model).count() == 0


def test_favorites_count_counts_all_users(api, trails):
    api("PUT", f"/api/trails/{trails['midzor']}/favorite", who="planinar")
    response = api("PUT", f"/api/trails/{trails['midzor']}/favorite", who="autor")

    assert response.get_json() == {"is_favorite": True, "favorites_count": 2}


@pytest.mark.parametrize("kind", ["favorite", "follow"])
def test_author_can_favorite_and_follow_own_trail(api, trails, kind):
    assert api("PUT", f"/api/trails/{trails['midzor']}/{kind}", who="autor").status_code == 200


@pytest.mark.parametrize("method", ["PUT", "DELETE"])
@pytest.mark.parametrize("kind", ["favorite", "follow"])
def test_link_missing_trail_returns_404(api, trails, method, kind):
    assert api(method, f"/api/trails/999999/{kind}", who="planinar").status_code == 404


# --- dozvole ---

@pytest.mark.parametrize("method, path", [
    ("PUT", "rating"),
    ("PUT", "favorite"),
    ("DELETE", "favorite"),
    ("PUT", "follow"),
    ("DELETE", "follow"),
])
def test_admin_and_anonymous_are_rejected(api, trails, method, path):
    url = f"/api/trails/{trails['midzor']}/{path}"
    body = {"value": 4} if path == "rating" else None

    assert api(method, url, json=body).status_code == 401
    assert api(method, url, who="admin", json=body).status_code == 403


@pytest.mark.parametrize("path", ["favorites", "follows"])
def test_my_lists_reject_admin_and_anonymous(api, path):
    assert api("GET", f"/api/users/me/{path}").status_code == 401
    assert api("GET", f"/api/users/me/{path}", who="admin").status_code == 403


# --- moje liste ---

@pytest.mark.parametrize("kind, path", [("favorite", "favorites"), ("follow", "follows")])
def test_my_list_shows_only_my_trails_newest_first(api, trails, kind, path):
    api("PUT", f"/api/trails/{trails['midzor']}/{kind}", who="planinar")
    api("PUT", f"/api/trails/{trails['babin_zub']}/{kind}", who="planinar")
    api("PUT", f"/api/trails/{trails['midzor']}/{kind}", who="planinar2")

    response = api("GET", f"/api/users/me/{path}", who="planinar")

    body = response.get_json()
    assert response.status_code == 200
    assert [item["name"] for item in body["items"]] == ["Babin zub", "Midžor"]
    assert body["total"] == 2
    assert {"rating_avg", "rating_count", "favorites_count", "author", "massif"} <= body["items"][0].keys()


def test_my_list_has_stats_and_pagination(api, trails, session, people):
    session.add(make_rating(people["planinar2"], session.get(Trail, trails["midzor"]), value=5))
    session.commit()
    api("PUT", f"/api/trails/{trails['midzor']}/favorite", who="planinar")
    api("PUT", f"/api/trails/{trails['babin_zub']}/favorite", who="planinar")

    response = api("GET", "/api/users/me/favorites?page=2&per_page=1", who="planinar")

    body = response.get_json()
    assert (body["page"], body["per_page"], body["total"]) == (2, 1, 2)
    assert body["items"][0]["name"] == "Midžor"
    assert body["items"][0]["rating_avg"] == 5.0
    assert body["items"][0]["favorites_count"] == 1


def test_removed_trail_disappears_from_my_list(api, trails):
    url = f"/api/trails/{trails['midzor']}/follow"
    api("PUT", url, who="planinar")
    api("DELETE", url, who="planinar")

    assert api("GET", "/api/users/me/follows", who="planinar").get_json()["total"] == 0


def test_my_list_rejects_invalid_page(api):
    assert api("GET", "/api/users/me/favorites?page=0", who="planinar").status_code == 400


# --- stanje na stranici staze ---

def test_trail_page_shows_viewer_state(api, trails):
    url = f"/api/trails/{trails['midzor']}"
    assert api("GET", url, who="planinar").get_json()["viewer"] == {
        "rating": None, "is_favorite": False, "is_following": False,
    }

    rate(api, trails["midzor"], 4)
    api("PUT", f"{url}/favorite", who="planinar")
    api("PUT", f"{url}/follow", who="planinar")

    assert api("GET", url, who="planinar").get_json()["viewer"] == {
        "rating": 4, "is_favorite": True, "is_following": True,
    }
    # Drugi korisnik vidi svoje stanje, a ne tuđe
    assert api("GET", url, who="planinar2").get_json()["viewer"] == {
        "rating": None, "is_favorite": False, "is_following": False,
    }


def test_trail_list_has_no_viewer(api, trails):
    items = api("GET", "/api/trails", who="planinar").get_json()["items"]
    assert all("viewer" not in item for item in items)
