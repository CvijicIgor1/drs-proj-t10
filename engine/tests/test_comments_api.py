"""Komentari na stazama i imejl autoru staze (#17)."""
import io
import json
from unittest.mock import Mock

import pytest
from flask_jwt_extended import create_access_token

from app.models import Comment, Trail
from app.repositories.comment_repository import CommentRepository
from app.services import comment_service, email_service, storage
from app.utils import auth as auth_utils
from tests.factories import make_comment, make_massif, make_trail, make_user


# --- priprema ---

@pytest.fixture
def people(session):
    users = {
        "autor": make_user(email="autor@test.rs", role="autor", first_name="Ana"),
        "planinar": make_user(
            email="planinar@test.rs", role="planinar", first_name="Marko", last_name="Petrović"
        ),
        "admin": make_user(email="admin@test.rs", role="administrator"),
    }
    session.add_all(users.values())
    session.commit()  # flush nije dovoljan: Flask posle zahteva zatvara sesiju
    return users


@pytest.fixture
def trail_id(session, people):
    trail = make_trail(people["autor"], make_massif("Stara planina"), name="Midžor")
    session.add(trail)
    session.commit()
    return trail.id


@pytest.fixture
def emails(monkeypatch):
    """Beleži imejlove umesto RQ reda."""
    sent = []
    monkeypatch.setattr(
        comment_service, "enqueue_email",
        lambda to, subject, template, **data: sent.append((to, subject, template, data)),
    )
    return sent


@pytest.fixture
def images(monkeypatch):
    calls = {"uploaded": [], "deleted": []}

    def fake_upload(file, folder):
        calls["uploaded"].append(folder)
        return "https://img.test/c.jpg", "comments/1"

    monkeypatch.setattr(storage, "upload_image", fake_upload)
    monkeypatch.setattr(storage, "delete_image", lambda public_id: calls["deleted"].append(public_id))
    return calls


@pytest.fixture
def api(app, session, people, monkeypatch):
    monkeypatch.setattr(auth_utils, "redis_client", Mock(exists=Mock(return_value=0)))
    client = app.test_client()
    ids = {key: user.id for key, user in people.items()}

    def call(method, url, who=None, **kwargs):
        headers = kwargs.pop("headers", {})
        if who:
            headers["Authorization"] = f"Bearer {create_access_token(identity=str(ids[who]))}"
        return client.open(url, method=method, headers=headers, **kwargs)

    return call


def post_comment(api, trail_id, payload, who="planinar", image=False):
    url = f"/api/trails/{trail_id}/comments"
    if not image:
        return api("POST", url, who=who, json=payload)
    data = {"data": json.dumps(payload), "image": (io.BytesIO(b"slika"), "slika.jpg")}
    return api("POST", url, who=who, data=data, content_type="multipart/form-data")


VALID = {"title": "  Odlična staza  ", "body": "Lepo obeležena.\nPreporuka!"}


# --- dodavanje ---

def test_comment_without_image(api, trail_id, emails):
    response = post_comment(api, trail_id, VALID)

    assert response.status_code == 201
    body = response.get_json()
    assert body["title"] == "Odlična staza"
    assert body["body"] == "Lepo obeležena.\nPreporuka!"
    assert body["image_url"] is None
    assert body["trail_id"] == trail_id
    assert body["user"]["first_name"] == "Marko"
    assert "email" not in body["user"]


def test_comment_with_image(api, trail_id, emails, images, session):
    response = post_comment(api, trail_id, VALID, image=True)

    assert response.status_code == 201
    assert response.get_json()["image_url"] == "https://img.test/c.jpg"
    assert images["uploaded"] == [storage.COMMENTS_FOLDER]
    comment = session.get(Comment, response.get_json()["id"])
    assert comment.image_public_id == "comments/1"


def test_multipart_comment_without_image(api, trail_id, emails, images):
    response = api(
        "POST", f"/api/trails/{trail_id}/comments", who="planinar",
        data={"data": json.dumps(VALID)}, content_type="multipart/form-data",
    )

    assert response.status_code == 201
    assert images["uploaded"] == []


@pytest.mark.parametrize("field", ["title", "body"])
@pytest.mark.parametrize("value", ["", "   \n\t", None])
def test_empty_title_or_body_returns_422(api, trail_id, emails, field, value):
    response = post_comment(api, trail_id, {**VALID, field: value})

    assert response.status_code == 422
    assert field in response.get_json()["error"]["fields"]
    assert emails == []


@pytest.mark.parametrize("field, limit", [("title", 120), ("body", 2000)])
def test_too_long_text_returns_422(api, trail_id, emails, field, limit):
    assert post_comment(api, trail_id, {**VALID, field: "a" * limit}).status_code == 201

    response = post_comment(api, trail_id, {**VALID, field: "a" * (limit + 1)})
    assert response.status_code == 422
    assert field in response.get_json()["error"]["fields"]


def test_author_can_comment_own_trail(api, trail_id, emails):
    assert post_comment(api, trail_id, VALID, who="autor").status_code == 201


def test_admin_cannot_comment(api, trail_id, emails):
    assert post_comment(api, trail_id, VALID, who="admin").status_code == 403


def test_comment_requires_login(api, trail_id):
    assert post_comment(api, trail_id, VALID, who=None).status_code == 401


def test_comment_on_missing_trail_returns_404(api, emails):
    assert post_comment(api, 999999, {}).status_code == 404


def test_failed_save_deletes_uploaded_image(api, trail_id, emails, images, monkeypatch):
    monkeypatch.setattr(CommentRepository, "add", Mock(side_effect=RuntimeError("baza")))

    response = post_comment(api, trail_id, VALID, image=True)

    assert response.status_code == 500
    assert images["deleted"] == ["comments/1"]
    assert emails == []


# --- imejl autoru ---

def test_email_sent_to_trail_author(api, app, trail_id, emails):
    app.config["CLIENT_URL"] = "http://klijent.test/, http://drugi.test"
    payload = {"title": "Naslov", "body": "Ceo tekst komentara, " + "x" * 1500}

    post_comment(api, trail_id, payload)

    assert len(emails) == 1
    to, subject, template, data = emails[0]
    assert to == "autor@test.rs"
    assert "Midžor" in subject
    assert template == "trail_comment"
    assert data["commenter_name"] == "Marko Petrović"
    assert data["trail_name"] == "Midžor"
    assert data["trail_url"] == f"http://klijent.test/staze/{trail_id}"
    assert data["comment_body"] == payload["body"]


def test_no_email_for_comment_on_own_trail(api, trail_id, emails):
    post_comment(api, trail_id, VALID, who="autor")

    assert emails == []


def test_comment_succeeds_when_email_queue_is_down(api, trail_id, monkeypatch):
    monkeypatch.setattr(email_service, "Queue", Mock(side_effect=ConnectionError("Redis")))

    assert post_comment(api, trail_id, VALID).status_code == 201


def test_email_template_escapes_html(web_app):
    with web_app.test_request_context():
        from flask import render_template

        html = render_template(
            "emails/trail_comment.html",
            author_first_name="Ana",
            commenter_name="<b>Marko</b>",
            trail_name="Midžor",
            trail_url="http://klijent.test/staze/1",
            comment_title="<i>Naslov</i>",
            comment_body="<script>alert('x')</script>",
        )

    assert "<script>" not in html
    assert "&lt;script&gt;alert(&#39;x&#39;)&lt;/script&gt;" in html
    assert "&lt;b&gt;Marko&lt;/b&gt;" in html
    assert "&lt;i&gt;Naslov&lt;/i&gt;" in html
    assert 'href="http://klijent.test/staze/1"' in html


# --- lista ---

def test_list_newest_first_without_email(api, session, people, trail_id):
    trail = session.get(Trail, trail_id)
    first = make_comment(people["planinar"], trail, title="Prvi")
    session.add(first)
    session.commit()
    second = make_comment(people["autor"], trail, title="Drugi")
    session.add(second)
    session.commit()

    response = api("GET", f"/api/trails/{trail_id}/comments?page=1&per_page=1", who="admin")

    assert response.status_code == 200
    body = response.get_json()
    assert body["total"] == 2
    assert [item["title"] for item in body["items"]] == ["Drugi"]
    assert "email" not in body["items"][0]["user"]


def test_list_on_missing_trail_returns_404(api):
    assert api("GET", "/api/trails/999999/comments", who="planinar").status_code == 404
