from flask import Blueprint, jsonify
from flask_jwt_extended import get_jwt, jwt_required

from ..schemas.auth import LoginSchema, RegisterSchema, UserSchema
from ..services import auth_service
from ..utils.validation import load_body

auth_bp = Blueprint("auth", __name__)


@auth_bp.post("/auth/register")
def register():
    data, _ = load_body(RegisterSchema())
    user = auth_service.register_user(data)
    return jsonify(UserSchema().dump(user)), 201


@auth_bp.post("/auth/login")
def login():
    data, _ = load_body(LoginSchema())
    token, user = auth_service.login_user(data["email"], data["password"])
    return jsonify(access_token=token, user=UserSchema().dump(user)), 200


@auth_bp.post("/auth/logout")
@jwt_required()
def logout():
    claims = get_jwt()
    auth_service.logout(claims["jti"], claims["exp"])
    return "", 204