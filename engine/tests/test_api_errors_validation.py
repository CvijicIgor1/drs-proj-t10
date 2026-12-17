from io import BytesIO

import pytest
from flask import abort, jsonify
from marshmallow import Schema, fields

from app.utils.validation import load_body


class RequestSchema(Schema):
    email = fields.Email(
        required=True,
        error_messages={"invalid": "Neispravan format."},
    )
    name = fields.String(required=True)


@pytest.fixture
def client(web_app):
    @web_app.get("/__test__/get-only")
    def get_only():
        return jsonify(status="ok")

    @web_app.get("/__test__/http-error/<int:status>")
    def http_error(status):
        abort(status)

    @web_app.post("/__test__/body")
    def validate_request_body():
        data, image = load_body(RequestSchema())
        return jsonify(
            data=data,
            image=image.filename if image is not None else None,
        )

    return web_app.test_client()


def test_not_found_uses_common_error_response(client):
    response = client.get("/__test__/missing")

    assert response.status_code == 404
    assert response.get_json() == {
        "error": {
            "code": "not_found",
            "message": "Traženi resurs ne postoji.",
            "fields": {},
        }
    }


def test_method_not_allowed_uses_common_error_response_and_keeps_allow_header(client):
    response = client.post("/__test__/get-only")

    assert response.status_code == 405
    assert response.get_json()["error"]["code"] == "method_not_allowed"
    assert "GET" in response.headers["Allow"]


@pytest.mark.parametrize(
    ("status", "error_code", "message"),
    [
        (400, "bad_request", "Neispravan zahtev."),
        (401, "unauthorized", "Niste prijavljeni."),
        (403, "forbidden", "Nemate pravo pristupa."),
        (409, "conflict", "Došlo je do konflikta."),
        (413, "payload_too_large", "Fajl je prevelik."),
        (422, "validation_error", "Podaci nisu ispravni."),
        (429, "too_many_requests", "Previše zahteva."),
        (500, "internal_error", "Došlo je do greške na serveru."),
    ],
    ids=["400", "401", "403", "409", "413", "422", "429", "500"],
)
def test_http_errors_use_common_response_shape(client, status, error_code, message):
    response = client.get(f"/__test__/http-error/{status}")

    assert response.status_code == status
    assert response.get_json() == {
        "error": {
            "code": error_code,
            "message": message,
            "fields": {},
        }
    }


def test_unexpected_error_is_logged_and_details_are_not_returned(client, caplog):
    @client.application.get("/__test__/unexpected")
    def unexpected_error():
        raise RuntimeError("sensitive internal detail")

    response = client.get("/__test__/unexpected")

    assert response.status_code == 500
    assert response.get_json() == {
        "error": {
            "code": "internal_error",
            "message": "Došlo je do greške na serveru.",
            "fields": {},
        }
    }
    assert "sensitive internal detail" not in response.get_data(as_text=True)
    assert "sensitive internal detail" in caplog.text


def test_valid_json_body_is_loaded_and_has_no_image(client):
    response = client.post(
        "/__test__/body",
        json={"email": "ana@example.com", "name": "Ana"},
    )

    assert response.status_code == 200
    assert response.get_json() == {
        "data": {"email": "ana@example.com", "name": "Ana"},
        "image": None,
    }


def test_invalid_field_returns_validation_error_for_that_field(client):
    response = client.post(
        "/__test__/body",
        json={"email": "not-an-email", "name": "Ana"},
    )

    assert response.status_code == 422
    assert response.get_json() == {
        "error": {
            "code": "validation_error",
            "message": "Podaci nisu ispravni.",
            "fields": {"email": "Neispravan format."},
        }
    }


def test_malformed_json_returns_bad_request(client):
    response = client.post(
        "/__test__/body",
        data='{"email":',
        content_type="application/json",
    )

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "bad_request"


@pytest.mark.parametrize(
    "data",
    [None, "not-json"],
    ids=["missing-data", "malformed-data"],
)
def test_invalid_multipart_data_returns_bad_request(client, data):
    form = {} if data is None else {"data": data}
    response = client.post("/__test__/body", data=form, content_type="multipart/form-data")

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "bad_request"


def test_multipart_body_loads_json_and_optional_image(client):
    response = client.post(
        "/__test__/body",
        data={
            "data": '{"email":"ana@example.com","name":"Ana"}',
            "image": (BytesIO(b"image content"), "profile.png"),
        },
        content_type="multipart/form-data",
    )

    assert response.status_code == 200
    assert response.get_json() == {
        "data": {"email": "ana@example.com", "name": "Ana"},
        "image": "profile.png",
    }


def test_unsupported_body_content_type_returns_415(client):
    response = client.post(
        "/__test__/body",
        data="email=ana%40example.com",
        content_type="application/x-www-form-urlencoded",
    )

    assert response.status_code == 415
    assert response.get_json()["error"]["code"] == "http_error"