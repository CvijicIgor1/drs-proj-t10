import io
from contextlib import contextmanager

import pytest
from PIL import Image

from app.repositories.users import UserRepository
from app.services import storage, user_service
from tests.test_auth_api import (  # noqa: F401
    auth_header,
    client,
    fake_redis,
    login,
    register,
)


@pytest.fixture
def headers(client):
    register(client)
    return auth_header(client)


@pytest.fixture
def cloudinary(monkeypatch):
    class FakeCloudinary:
        def __init__(self):
            self.uploads = []
            self.destroyed = []
            self.fail_upload = False
            self.fail_destroy = False

        def upload(self, file, **options):
            if self.fail_upload:
                raise TimeoutError("timeout")
            self.uploads.append(options["folder"])
            public_id = f"{options['folder']}/img{len(self.uploads)}"
            return {
                "secure_url": f"https://res.cloudinary.com/demo/{public_id}.jpg",
                "public_id": public_id,
            }

        def destroy(self, public_id, **options):
            if self.fail_destroy:
                raise TimeoutError("timeout")
            self.destroyed.append(public_id)
            return {"result": "ok"}

    fake = FakeCloudinary()
    monkeypatch.setattr(storage.cloudinary.uploader, "upload", fake.upload)
    monkeypatch.setattr(storage.cloudinary.uploader, "destroy", fake.destroy)
    return fake


def jpeg_bytes():
    buffer = io.BytesIO()
    Image.new("RGB", (8, 8), "green").save(buffer, format="JPEG")
    return buffer.getvalue()


def put_avatar(client, headers, data=None, name="slika.jpg"):
    return client.put(
        "/api/users/me/avatar",
        headers=headers,
        data={"image": (io.BytesIO(data or jpeg_bytes()), name)},
        content_type="multipart/form-data",
    )


@pytest.mark.parametrize(
    "method, url",
    [
        ("patch", "/api/users/me"),
        ("put", "/api/users/me/password"),
        ("put", "/api/users/me/avatar"),
        ("delete", "/api/users/me/avatar"),
    ],
)
def test_profile_routes_require_token(client, method, url):
    assert getattr(client, method)(url).status_code == 401


# --- PATCH /api/users/me ---


def test_patch_updates_profile(client, headers):
    response = client.patch(
        "/api/users/me",
        headers=headers,
        json={"first_name": "Jelena", "country": "Hrvatska", "street_number": "7"},
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["first_name"] == "Jelena"
    assert body["country"] == "Hrvatska"
    assert body["last_name"] == "Anić"  # neposlata polja ostaju ista
    assert client.get("/api/users/me", headers=headers).get_json()["street_number"] == "7"


def test_patch_ignores_role_and_password(client, headers):
    response = client.patch(
        "/api/users/me",
        headers=headers,
        json={"role": "administrator", "password": "NovaLozinka1"},
    )

    assert response.status_code == 200
    assert response.get_json()["role"] == "planinar"
    assert login(client).status_code == 200  # stara lozinka i dalje važi


def test_patch_email_is_normalized_and_must_be_unique(client, headers):
    register(client, email="bora@example.com")

    taken = client.patch("/api/users/me", headers=headers, json={"email": "BORA@example.com"})
    assert taken.status_code == 409
    assert "email" in taken.get_json()["error"]["fields"]

    changed = client.patch("/api/users/me", headers=headers, json={"email": "  Nova@Example.COM "})
    assert changed.status_code == 200
    assert changed.get_json()["email"] == "nova@example.com"
    assert login(client, email="nova@example.com").status_code == 200


def test_patch_own_email_in_other_case_is_not_a_conflict(client, headers):
    response = client.patch("/api/users/me", headers=headers, json={"email": "ANA@example.com"})

    assert response.status_code == 200
    assert response.get_json()["email"] == "ana@example.com"


@pytest.mark.parametrize(
    "payload, field",
    [
        ({"birth_date": "2999-01-01"}, "birth_date"),
        ({"first_name": None}, "first_name"),
        ({"first_name": "   "}, "first_name"),
        ({"email": "nije-imejl"}, "email"),
        ({"gender": "nepoznato"}, "gender"),
    ],
)
def test_patch_validation_returns_422(client, headers, payload, field):
    response = client.patch("/api/users/me", headers=headers, json=payload)

    assert response.status_code == 422
    assert field in response.get_json()["error"]["fields"]


# --- PUT /api/users/me/password ---


def test_change_password(client, headers):
    response = client.put(
        "/api/users/me/password",
        headers=headers,
        json={"current_password": "Lozinka123", "new_password": "NovaLozinka1"},
    )

    assert response.status_code == 204
    assert login(client, password="NovaLozinka1").status_code == 200
    assert login(client, password="Lozinka123").status_code == 401


def test_change_password_requires_correct_current_password(client, headers):
    response = client.put(
        "/api/users/me/password",
        headers=headers,
        json={"current_password": "Pogresna1", "new_password": "NovaLozinka1"},
    )

    assert response.status_code == 422
    assert "current_password" in response.get_json()["error"]["fields"]
    assert login(client).status_code == 200  # lozinka nije promenjena


def test_change_password_over_72_bytes_current_is_a_422_not_a_crash(client, headers):
    response = client.put(
        "/api/users/me/password",
        headers=headers,
        json={"current_password": "š" * 40, "new_password": "NovaLozinka1"},
    )

    assert response.status_code == 422


def test_change_password_validates_new_password(client, headers):
    response = client.put(
        "/api/users/me/password",
        headers=headers,
        json={"current_password": "Lozinka123", "new_password": "Ab1"},
    )

    assert response.status_code == 422
    assert "new_password" in response.get_json()["error"]["fields"]


# --- PUT / DELETE /api/users/me/avatar ---


def test_put_avatar_uploads_and_replaces_old_one(client, headers, cloudinary):
    first = put_avatar(client, headers)
    assert first.status_code == 200
    assert first.get_json()["image_url"].endswith("img1.jpg")
    assert cloudinary.uploads == ["planinarska/avatars"]
    assert cloudinary.destroyed == []

    second = put_avatar(client, headers)
    assert second.get_json()["image_url"].endswith("img2.jpg")
    assert cloudinary.destroyed == ["planinarska/avatars/img1"]
    saved = UserRepository().get_by_email("ana@example.com")
    assert saved.image_public_id == "planinarska/avatars/img2"


def test_put_avatar_rejects_fake_image(client, headers, cloudinary):
    response = put_avatar(client, headers, data=b"ovo nije slika")

    assert response.status_code == 422
    assert "image" in response.get_json()["error"]["fields"]
    assert cloudinary.uploads == []


def test_put_avatar_without_image_part_is_422(client, headers, cloudinary):
    response = client.put(
        "/api/users/me/avatar",
        headers=headers,
        data={"drugo_polje": "x"},
        content_type="multipart/form-data",
    )

    assert response.status_code == 422


def test_put_avatar_with_json_body_is_415(client, headers):
    assert client.put("/api/users/me/avatar", headers=headers, json={}).status_code == 415


def test_unavailable_cloudinary_returns_502_and_keeps_profile(client, headers, cloudinary):
    cloudinary.fail_upload = True

    response = put_avatar(client, headers)

    assert response.status_code == 502
    assert client.get("/api/users/me", headers=headers).get_json()["image_url"] is None


def test_failed_delete_of_old_avatar_does_not_fail_the_request(client, headers, cloudinary):
    put_avatar(client, headers)
    cloudinary.fail_destroy = True

    response = put_avatar(client, headers)

    assert response.status_code == 200
    assert response.get_json()["image_url"].endswith("img2.jpg")


def test_new_image_is_deleted_when_database_save_fails(client, headers, cloudinary, monkeypatch):
    @contextmanager
    def broken_transaction():
        raise RuntimeError("baza nije dostupna")
        yield

    monkeypatch.setattr(user_service, "transaction", broken_transaction)

    response = put_avatar(client, headers)

    assert response.status_code == 500
    assert cloudinary.destroyed == ["planinarska/avatars/img1"]


def test_delete_avatar(client, headers, cloudinary):
    put_avatar(client, headers)

    response = client.delete("/api/users/me/avatar", headers=headers)

    assert response.status_code == 204
    assert cloudinary.destroyed == ["planinarska/avatars/img1"]
    assert client.get("/api/users/me", headers=headers).get_json()["image_url"] is None


def test_delete_avatar_without_avatar_is_fine(client, headers, cloudinary):
    response = client.delete("/api/users/me/avatar", headers=headers)

    assert response.status_code == 204
    assert cloudinary.destroyed == []