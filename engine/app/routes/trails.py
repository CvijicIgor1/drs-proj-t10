"""Rute za masive i staze (#13). Samo HTTP: čitanje zahteva, servis, status kod."""
from flask import Blueprint, jsonify, request, url_for
from flask_jwt_extended import current_user, jwt_required

from ..schemas.trail import (
    MassifSchema,
    TrailDetailSchema,
    TrailInputSchema,
    TrailListItemSchema,
    TrailQuerySchema,
)
from ..services.trail_service import TrailService
from ..utils.auth import roles_required
from ..utils.pagination import page_to_dict, pagination_params
from ..utils.validation import load_body

trails_bp = Blueprint("trails", __name__)


@trails_bp.get("/massifs")
@jwt_required()
def list_massifs():
    return jsonify(items=MassifSchema(many=True).dump(TrailService().list_massifs()))


@trails_bp.get("/trails")
@jwt_required()
def list_trails():
    page, per_page = pagination_params()
    query = TrailQuerySchema().load(request.args.to_dict())
    result = TrailService().search(**query, page=page, per_page=per_page)
    return jsonify(page_to_dict(result, TrailListItemSchema()))


@trails_bp.get("/trails/<int:trail_id>")
@jwt_required()
def get_trail(trail_id):
    return jsonify(TrailDetailSchema().dump(TrailService().get(trail_id)))


@trails_bp.post("/trails")
@roles_required("autor")
def create_trail():
    data, image = load_body(TrailInputSchema())
    trail = TrailService().create(current_user, data, image)
    location = url_for("trails.get_trail", trail_id=trail.id)
    return jsonify(TrailDetailSchema().dump(trail)), 201, {"Location": location}


@trails_bp.put("/trails/<int:trail_id>")
@jwt_required()
def update_trail(trail_id):
    service = TrailService()
    service.get_owned(current_user, trail_id)  # 404 ili 403 pre validacije podataka
    data, image = load_body(TrailInputSchema())
    trail = service.update(current_user, trail_id, data, image)
    return jsonify(TrailDetailSchema().dump(trail))


@trails_bp.delete("/trails/<int:trail_id>")
@jwt_required()
def delete_trail(trail_id):
    TrailService().delete(current_user, trail_id)
    return "", 204
