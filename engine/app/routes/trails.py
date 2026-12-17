"""Rute za masive i staze (#13). Samo HTTP: čitanje zahteva, servis, status kod."""
from flask import Blueprint, jsonify, request, url_for

from app.schemas.trail import (
    MassifSchema, TrailDetailSchema, TrailInputSchema, TrailListItemSchema, TrailQuerySchema,
)
from app.services.trail_service import TrailService
from app.utils.privremeno import (
    ApiError, api_error_response, current_user, load_body, load_data, roles_required,
)

trails_bp = Blueprint("trails", __name__, url_prefix="/api")

# TODO(#2): kada Danko doda centralni error handler, ovo obrisati
trails_bp.register_error_handler(ApiError, api_error_response)

_massifs = MassifSchema(many=True)
_list_item = TrailListItemSchema()
_detail = TrailDetailSchema()


def _service():
    return TrailService()


def _trail_json(service, trail):
    body = _detail.dump(trail)
    body.update(service.stats_for([trail])[trail.id])
    return body


@trails_bp.get("/massifs")
@roles_required()
def list_massifs():
    return jsonify(items=_massifs.dump(_service().list_massifs()))


@trails_bp.get("/trails")
@roles_required()
def list_trails():
    params = load_data(TrailQuerySchema(), request.args.to_dict())
    service = _service()
    page = service.search(**params)

    stats = service.stats_for(page.items)
    items = []
    for trail in page.items:
        item = _list_item.dump(trail)
        item.update(stats[trail.id])
        items.append(item)
    return jsonify(items=items, page=page.page, per_page=page.per_page, total=page.total)


@trails_bp.get("/trails/<int:trail_id>")
@roles_required()
def get_trail(trail_id):
    service = _service()
    return jsonify(_trail_json(service, service.get(trail_id)))


@trails_bp.post("/trails")
@roles_required("autor")
def create_trail():
    data = load_body(TrailInputSchema())
    service = _service()
    trail = service.create(current_user(), data, request.files.get("image"))
    response = jsonify(_trail_json(service, trail))
    response.status_code = 201
    response.headers["Location"] = url_for("trails.get_trail", trail_id=trail.id)
    return response


@trails_bp.put("/trails/<int:trail_id>")
@roles_required()
def update_trail(trail_id):
    service = _service()
    service.get_owned(current_user(), trail_id)  # 404 ili 403 pre validacije podataka
    data = load_body(TrailInputSchema())
    trail = service.update(current_user(), trail_id, data, request.files.get("image"))
    return jsonify(_trail_json(service, trail))


@trails_bp.delete("/trails/<int:trail_id>")
@roles_required()
def delete_trail(trail_id):
    _service().delete(current_user(), trail_id)
    return "", 204
