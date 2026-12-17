"""API za staze (#13): dozvole, validacija, izmena, brisanje i lista."""
import io
import json

import pytest
from flask_jwt_extended import create_access_token

import app.services.trail_service as trail_service
from app.repositories.trail_repository import TrailRepository
from tests.factories import make_massif, make_trail, make_user


# --- priprema ---

@pytest.fixture
def images(monkeypatch):
    """BeleÅ¾i otpremanje i brisanje slika umesto pravog servisa za slike."""
    calls = {"uploaded": [], "deleted": []}

    def fake_upload(file, folder):
        n = len(calls["uploaded"]) + 1
        calls["uploaded"].append(folder)
        return f"https://img.test/{n}.jpg", f"trails/{n}"

    def fake_delete(public_id):
        calls["deleted"].append(public_id)

    monkeypatch.setattr(trail_service, "upload_image", fake_upload)
    monkeypatch.setattr(trail_service, "delete_image", fake_delete)
    return calls


@pytest.fixture
def people(session):
    users = {
        "autor": make_user(email="autor@test.rs", role="autor"),
        "drugi_autor": make_user(email="drugi@test.rs", role="autor"),
        "planinar": make_user(email="planinar@test.rs", role="planinar"),
        "admin": make_user(email="admin@test.rs", role="administrator"),
    }
    session.add_all(users.values())
    session.commit()  # flush nije dovoljan: Flask posle zahteva zatvara sesiju
    return {key: user.id for key, user in users.items()}


@pytest.fixture
def massif_ids(session):
    stara, tara = make_massif("Stara planina"), make_massif("Tara")
    session.add_all([stara, tara])
    session.commit()  # flush nije dovoljan: Flask posle zahteva zatvara sesiju
    return {"stara": stara.id, "tara": tara.id}


@pytest.fixture
def api(app, session, people):
    client = app.test_client()

    def call(method, url, who=None, **kwargs):
        headers = kwargs.pop("headers", {})
        if who:
            token = create_access_token(identity=str(people[who]))
            headers["Authorization"] = f"Bearer {token}"
        return client.open(url, method=method, headers=headers, **kwargs)

    return call


def valid_payload(massif_id, **overrides):
    payload = {
        "name": "Uspon na MidÅ¾or sa Babinog zuba",
        "massif_id": massif_id,
        "trail_type": "uspon_na_vrh",
        "difficulty": "zahtevna",
        "length_km": 14.5,
        "elevation_gain_m": 850,
        "peak_elevation_m": 2169,
        "peak_lat": 43.3958,
        "peak_lon": 22.6767,
        "seasons": ["leto", "jesen"],
        "start_time_of_day": "rano_jutro",
        "duration_min": 390,
        "group_size_min": 2,
        "group_size_max": 8,
        "equipment": ["planinarske cipele", "Å¡tapovi", "voda 2 l"],
        "steps": [
            {"title": "Babin zub â€“ Å½arkova Äuka", "description": "Markiranom stazom kroz klek."},
            {"title": "Å½arkova Äuka â€“ MidÅ¾or", "description": "Grebenom do vrha."},
        ],
        "is_marked": True,
        "has_water_source": False,
        "has_mountain_hut": True,
        "is_kid_friendly": False,
        "pets_allowed": True,
    }
    payload.update(overrides)
    return payload


def multipart(payload, with_image=True):
    data = {"data": json.dumps(payload)}
    if with_image:
        data["image"] = (io.BytesIO(b"fake image"), "staza.jpg")
    return {"data": data, "content_type": "multipart/form-data"}


@pytest.fixture
def created(api, massif_ids, images):
    """Staza koju je objavio `autor`."""
    response = api("POST", "/api/trails", who="autor", **multipart(valid_payload(massif_ids["stara"])))
    assert response.status_code == 201, response.get_json()
    return response.get_json()


# --- prijava i masivi ---

def test_requires_login(api):
    assert api("GET", "/api/trails").status_code == 401
    assert api("GET", "/api/massifs").status_code == 401


def test_list_massifs_sorted(api, massif_ids):
    response = api("GET", "/api/massifs", who="planinar")

    assert response.status_code == 200, response.get_json()
    assert [m["name"] for m in response.get_json()["items"]] == ["Stara planina", "Tara"]


# --- dodavanje ---

def test_author_creates_trail_with_all_fields(api, massif_ids, images, people):
    payload = valid_payload(massif_ids["stara"])

    response = api("POST", "/api/trails", who="autor", **multipart(payload))

    assert response.status_code == 201
    body = response.get_json()
    assert response.headers["Location"].endswith(f"/api/trails/{body['id']}")

    fetched = api("GET", f"/api/trails/{body['id']}", who="planinar").get_json()
    for key in ("name", "trail_type", "difficulty", "length_km", "elevation_gain_m",
                "peak_elevation_m", "peak_lat", "peak_lon", "seasons", "start_time_of_day",
                "duration_min", "group_size_min", "group_size_max", "equipment",
                "is_marked", "has_water_source", "has_mountain_hut", "is_kid_friendly",
                "pets_allowed"):
        assert fetched[key] == payload[key], key
    assert fetched["massif"] == {"id": massif_ids["stara"], "name": "Stara planina"}
    assert [s["title"] for s in fetched["steps"]] == [s["title"] for s in payload["steps"]]
    assert [s["position"] for s in fetched["steps"]] == [1, 2]
    assert fetched["author"]["id"] == people["autor"]
    assert "email" not in fetched["author"]
    assert fetched["image_url"] == "https://img.test/1.jpg"
    assert images["uploaded"] == ["planinarska/trails"]
    assert (fetched["rating_avg"], fetched["rating_count"], fetched["favorites_count"]) == (None, 0, 0)


@pytest.mark.parametrize("who", ["planinar", "admin"])
def test_only_author_role_can_create(api, massif_ids, images, who):
    response = api("POST", "/api/trails", who=who, **multipart(valid_payload(massif_ids["stara"])))

    assert response.status_code == 403
    assert images["uploaded"] == []


def test_image_is_required_on_create(api, massif_ids, images):
    response = api("POST", "/api/trails", who="autor",
                   **multipart(valid_payload(massif_ids["stara"]), with_image=False))

    assert response.status_code == 422
    assert "image" in response.get_json()["error"]["fields"]


@pytest.mark.parametrize("change, field", [
    ({"peak_lat": None}, "peak_lat"),
    ("drop:peak_lat", "peak_lat"),
    ("drop:peak_lon", "peak_lon"),
    ({"peak_lat": 95}, "peak_lat"),
    ({"peak_lon": -181}, "peak_lon"),
    ({"length_km": -3}, "length_km"),
    ({"length_km": 0}, "length_km"),
    ({"duration_min": 0}, "duration_min"),
    ({"elevation_gain_m": -1}, "elevation_gain_m"),
    ({"difficulty": "ekstremna"}, "difficulty"),
    ({"trail_type": "spiralna"}, "trail_type"),
    ({"seasons": []}, "seasons"),
    ({"seasons": ["leto", "monsun"]}, "seasons.1"),
    ({"start_time_of_day": "ponoc"}, "start_time_of_day"),
    ({"group_size_min": 8, "group_size_max": 4}, "group_size_max"),
    ({"steps": []}, "steps"),
    ({"steps": [{"title": "  ", "description": "x"}]}, "steps.0.title"),
    ({"name": "   "}, "name"),
    ({"massif_id": 999_999}, "massif_id"),
])
def test_create_validation(api, massif_ids, images, change, field):
    payload = valid_payload(massif_ids["stara"])
    if isinstance(change, str):
        payload.pop(change.removeprefix("drop:"))
    else:
        payload.update(change)

    response = api("POST", "/api/trails", who="autor", **multipart(payload))

    assert response.status_code == 422, response.get_json()
    error = response.get_json()["error"]
    assert error["code"] == "validation_error"
    assert field in error["fields"], error["fields"]
    assert images["uploaded"] == []


def test_create_rejects_broken_json(api, images):
    response = api("POST", "/api/trails", who="autor",
                   data={"data": "{ovo nije json", "image": (io.BytesIO(b"x"), "a.jpg")},
                   content_type="multipart/form-data")

    assert response.status_code == 400


def test_name_and_steps_are_trimmed(api, massif_ids, images):
    payload = valid_payload(massif_ids["stara"], name="  Tri Äuke  ",
                            steps=[{"title": " Polazak ", "description": " Od doma. "}])

    body = api("POST", "/api/trails", who="autor", **multipart(payload)).get_json()

    assert body["name"] == "Tri Äuke"
    assert body["steps"][0] == {"position": 1, "title": "Polazak", "description": "Od doma."}


def test_failed_save_deletes_uploaded_image(api, massif_ids, images, monkeypatch):
    def broken(self, trail, steps):
        raise RuntimeError("baza nije dostupna")

    monkeypatch.setattr(TrailRepository, "replace_steps", broken)

    with pytest.raises(RuntimeError):
        api("POST", "/api/trails", who="autor", **multipart(valid_payload(massif_ids["stara"])))

    assert images["deleted"] == ["trails/1"]


# --- izmena ---

def test_owner_updates_trail_and_steps_keeping_image(api, massif_ids, images, created):
    payload = valid_payload(
        massif_ids["tara"], name="Banjska stena", difficulty="laka", seasons=["zima"],
        steps=[{"title": "A", "description": "a"}, {"title": "B", "description": "b"},
               {"title": "C", "description": "c"}],
    )

    response = api("PUT", f"/api/trails/{created['id']}", who="autor",
                   **multipart(payload, with_image=False))

    assert response.status_code == 200
    body = api("GET", f"/api/trails/{created['id']}", who="autor").get_json()
    assert body["name"] == "Banjska stena"
    assert body["massif"]["name"] == "Tara"
    assert body["seasons"] == ["zima"]
    assert [s["title"] for s in body["steps"]] == ["A", "B", "C"]
    assert body["image_url"] == created["image_url"]
    assert images["deleted"] == []


def test_owner_replaces_image_and_old_one_is_deleted(api, massif_ids, images, created):
    response = api("PUT", f"/api/trails/{created['id']}", who="autor",
                   **multipart(valid_payload(massif_ids["stara"])))

    assert response.status_code == 200
    assert response.get_json()["image_url"] == "https://img.test/2.jpg"
    assert images["deleted"] == ["trails/1"]


@pytest.mark.parametrize("who", ["drugi_autor", "admin", "planinar"])
def test_only_owner_can_update(api, massif_ids, images, created, who):
    # I neispravni podaci dobijaju 403, jer se vlasniÅ¡tvo proverava pre validacije
    for payload in (valid_payload(massif_ids["stara"]), {"name": ""}):
        response = api("PUT", f"/api/trails/{created['id']}", who=who,
                       **multipart(payload, with_image=False))
        assert response.status_code == 403


def test_update_missing_trail_returns_404(api, massif_ids, images):
    response = api("PUT", "/api/trails/999999", who="autor",
                   **multipart(valid_payload(massif_ids["stara"]), with_image=False))

    assert response.status_code == 404
    assert response.get_json()["error"]["code"] == "not_found"


# --- brisanje ---

@pytest.mark.parametrize("who", ["drugi_autor", "admin", "planinar"])
def test_only_owner_can_delete(api, created, who):
    assert api("DELETE", f"/api/trails/{created['id']}", who=who).status_code == 403
    assert api("GET", f"/api/trails/{created['id']}", who=who).status_code == 200


def test_owner_deletes_trail_and_its_image(api, images, created):
    response = api("DELETE", f"/api/trails/{created['id']}", who="autor")

    assert response.status_code == 204
    assert api("GET", f"/api/trails/{created['id']}", who="autor").status_code == 404
    assert images["deleted"] == ["trails/1"]


def test_get_missing_trail_returns_404(api):
    assert api("GET", "/api/trails/999999", who="planinar").status_code == 404


# --- lista ---

@pytest.fixture
def listed(session, people, massif_ids):
    from app.extensions import db
    from app.models import Massif

    User = db.Model.registry._class_registry["User"]
    autor, drugi = session.get(User, people["autor"]), session.get(User, people["drugi_autor"])
    stara, tara = session.get(Massif, massif_ids["stara"]), session.get(Massif, massif_ids["tara"])
    session.add_all([
        make_trail(autor, stara, name="MidÅ¾or", difficulty="zahtevna", trail_type="uspon_na_vrh"),
        make_trail(autor, tara, name="Banjska stena", difficulty="laka", trail_type="kruzna"),
        make_trail(drugi, tara, name="Zaovine", difficulty="laka", trail_type="grebenska"),
    ])
    session.commit()  # flush nije dovoljan: Flask posle zahteva zatvara sesiju


def test_list_with_combined_filters(api, listed, people, massif_ids):
    url = f"/api/trails?massif_id={massif_ids['tara']}&difficulty=laka&author_id={people['autor']}"

    body = api("GET", url, who="planinar").get_json()

    assert body["total"] == 1
    assert [t["name"] for t in body["items"]] == ["Banjska stena"]
    assert body["items"][0]["massif"]["name"] == "Tara"


def test_list_pagination_and_sort(api, listed):
    body = api("GET", "/api/trails?sort=name&per_page=2&page=1", who="planinar").get_json()

    assert body["total"] == 3
    assert (body["page"], body["per_page"]) == (1, 2)
    assert [t["name"] for t in body["items"]] == ["Banjska stena", "MidÅ¾or"]


def test_list_filter_by_type_and_name(api, listed):
    assert api("GET", "/api/trails?type=grebenska", who="planinar").get_json()["total"] == 1
    assert api("GET", "/api/trails?q=STENA", who="planinar").get_json()["total"] == 1


@pytest.mark.parametrize("query, field", [
    ("sort=rating", "sort"),
    ("per_page=101", "per_page"),
    ("page=0", "page"),
    ("difficulty=teska", "difficulty"),
    ("type=spiralna", "type"),
    ("massif_id=abc", "massif_id"),
])
def test_list_rejects_invalid_params(api, query, field):
    response = api("GET", f"/api/trails?{query}", who="planinar")

    assert response.status_code == 422
    assert field in response.get_json()["error"]["fields"]
