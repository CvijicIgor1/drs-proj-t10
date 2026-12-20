from flask import Blueprint, abort, jsonify, request
from flask_jwt_extended import current_user, jwt_required

from ..schemas.auth import PasswordChangeSchema, UserSchema, profile_update_schema
from ..services import user_service
from ..utils.validation import load_body

users_bp = Blueprint("users", __name__)


@users_bp.get("/users/me")
@jwt_required()
def me():
    return jsonify(UserSchema().dump(current_user))


@users_bp.patch("/users/me")
@jwt_required()
def update_me():
    data, _ = load_body(profile_update_schema())
    user = user_service.update_profile(current_user._get_current_object(), data)
    return jsonify(UserSchema().dump(user))


@users_bp.put("/users/me/password")
@jwt_required()
def change_password():
    data, _ = load_body(PasswordChangeSchema())
    user_service.change_password(
        current_user._get_current_object(),
        data["current_password"],
        data["new_password"],
    )
    return "", 204


@users_bp.put("/users/me/avatar")
@jwt_required()
def set_avatar():
    if request.mimetype != "multipart/form-data":
        abort(415)
    user = user_service.set_avatar(
        current_user._get_current_object(), request.files.get("image")
    )
    return jsonify(UserSchema().dump(user))


@users_bp.delete("/users/me/avatar")
@jwt_required()
def remove_avatar():
    user_service.remove_avatar(current_user._get_current_object())
    return "", 204