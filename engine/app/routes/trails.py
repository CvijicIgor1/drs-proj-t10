"""Rute za masive i staze (#13), ocene, omiljene i praćenje (#16), komentare (#17)
i prognozu (#26).

Samo HTTP: čitanje zahteva, servis, status kod.
"""
from flask import Blueprint, jsonify, request, url_for
from flask_jwt_extended import current_user, jwt_required

from ..schemas.comment import CommentInputSchema, CommentSchema
from ..schemas.interaction import RatingInputSchema
from ..schemas.trail import (
    MassifSchema,
    TrailDetailSchema,
    TrailInputSchema,
    TrailListItemSchema,
    TrailQuerySchema,
)
from ..schemas.weather import WeatherSchema
from ..services.comment_service import CommentService
from ..services.trail_interaction_service import TrailInteractionService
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
    trail = TrailService().get(trail_id, viewer=current_user)
    return jsonify(TrailDetailSchema().dump(trail))


@trails_bp.get("/trails/<int:trail_id>/weather")
@jwt_required()
def trail_weather(trail_id):
    forecast = TrailService().forecast(trail_id)
    return jsonify(WeatherSchema().dump(forecast))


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


# --- ocene, omiljene i praćenje (#16): planinari i autori, ne administrator ---

@trails_bp.put("/trails/<int:trail_id>/rating")
@roles_required("planinar", "autor")
def rate_trail(trail_id):
    service = TrailInteractionService()
    service.check_can_rate(current_user, trail_id)  # 404 ili 403 pre validacije ocene
    data, _ = load_body(RatingInputSchema())
    return jsonify(service.rate(current_user, trail_id, data["value"]))


@trails_bp.put("/trails/<int:trail_id>/favorite")
@roles_required("planinar", "autor")
def add_favorite(trail_id):
    return jsonify(TrailInteractionService().set_favorite(current_user, trail_id, True))


@trails_bp.delete("/trails/<int:trail_id>/favorite")
@roles_required("planinar", "autor")
def remove_favorite(trail_id):
    return jsonify(TrailInteractionService().set_favorite(current_user, trail_id, False))


@trails_bp.put("/trails/<int:trail_id>/follow")
@roles_required("planinar", "autor")
def follow_trail(trail_id):
    return jsonify(TrailInteractionService().set_follow(current_user, trail_id, True))


@trails_bp.delete("/trails/<int:trail_id>/follow")
@roles_required("planinar", "autor")
def unfollow_trail(trail_id):
    return jsonify(TrailInteractionService().set_follow(current_user, trail_id, False))


@trails_bp.get("/users/me/favorites")
@roles_required("planinar", "autor")
def my_favorites():
    page, per_page = pagination_params()
    result = TrailInteractionService().list_favorites(current_user, page, per_page)
    return jsonify(page_to_dict(result, TrailListItemSchema()))


@trails_bp.get("/users/me/follows")
@roles_required("planinar", "autor")
def my_follows():
    page, per_page = pagination_params()
    result = TrailInteractionService().list_follows(current_user, page, per_page)
    return jsonify(page_to_dict(result, TrailListItemSchema()))


# --- komentari (#17) ---

@trails_bp.get("/trails/<int:trail_id>/comments")
@jwt_required()
def list_comments(trail_id):
    page, per_page = pagination_params()
    result = CommentService().list_for_trail(trail_id, page, per_page)
    return jsonify(page_to_dict(result, CommentSchema()))


@trails_bp.post("/trails/<int:trail_id>/comments")
@roles_required("planinar", "autor")
def create_comment(trail_id):
    service = CommentService()
    service.get_trail(trail_id)  # 404 pre validacije podataka
    data, image = load_body(CommentInputSchema())
    comment = service.create(current_user, trail_id, data, image)
    return jsonify(CommentSchema().dump(comment)), 201
