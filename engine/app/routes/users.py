from flask import Blueprint, jsonify
from flask_jwt_extended import current_user, jwt_required

from ..schemas.auth import UserSchema

users_bp = Blueprint("users", __name__)


@users_bp.get("/users/me")
@jwt_required()
def me():
    return jsonify(UserSchema().dump(current_user))