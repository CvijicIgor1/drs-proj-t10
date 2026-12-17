import pytest
from flask import jsonify
from marshmallow import Schema, fields

from app.repositories.base import Page
from app.utils.pagination import page_to_dict, pagination_params


class ItemSchema(Schema):
    name = fields.String()


@pytest.fixture
def client(web_app):
    @web_app.get("/__test__/items")
    def list_items():
        page, per_page = pagination_params()
        items = [
            {"name": f"item-{index}"}
            for index in range(1, min(per_page, 3) + 1)
        ]
        result = Page(items=items, total=250, page=page, per_page=per_page)
        return jsonify(page_to_dict(result, ItemSchema()))

    return web_app.test_client()


def test_pagination_uses_default_parameters_and_serializes_items(client):
    response = client.get("/__test__/items")

    assert response.status_code == 200
    assert response.get_json() == {
        "items": [
            {"name": "item-1"},
            {"name": "item-2"},
            {"name": "item-3"},
        ],
        "page": 1,
        "per_page": 20,
        "total": 250,
    }


def test_pagination_uses_requested_parameters(client):
    response = client.get("/__test__/items?page=4&per_page=2")

    assert response.status_code == 200
    assert response.get_json() == {
        "items": [{"name": "item-1"}, {"name": "item-2"}],
        "page": 4,
        "per_page": 2,
        "total": 250,
    }


def test_pagination_accepts_maximum_page_size(client):
    response = client.get("/__test__/items?page=2&per_page=100")

    assert response.status_code == 200
    assert response.get_json()["per_page"] == 100


@pytest.mark.parametrize(
    ("query", "reason"),
    [
        ("page=zero", "non-integer page"),
        ("per_page=many", "non-integer page size"),
        ("page=0", "zero page"),
        ("page=-1", "negative page"),
        ("per_page=0", "zero page size"),
        ("per_page=-1", "negative page size"),
        ("per_page=101", "page size above maximum"),
    ],
    ids=lambda value: value,
)
def test_invalid_pagination_parameters_return_bad_request(client, query, reason):
    response = client.get(f"/__test__/items?{query}")

    assert response.status_code == 400, reason
    assert response.get_json()["error"]["code"] == "bad_request"