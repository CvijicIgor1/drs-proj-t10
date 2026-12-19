from functools import wraps

from flask import abort, jsonify
from flask_jwt_extended import current_user, verify_jwt_in_request

from ..extensions import jwt, redis_client
from ..models.users import Role
from ..repositories.users import UserRepository


def _unauthorized():
    return jsonify(error={
        "code": "unauthorized",
        "message": "Niste prijavljeni.",
        "fields": {},
    }), 401


def register_jwt_callbacks():
    @jwt.user_lookup_loader
    def load_user(jwt_header, jwt_data):
        try:
            user_id = int(jwt_data["sub"])
        except (KeyError, ValueError):
            return None
        return UserRepository().get(user_id)

    @jwt.token_in_blocklist_loader
    def is_revoked(jwt_header, jwt_data):
        return bool(redis_client.exists(f"jwt:blacklist:{jwt_data['jti']}"))

    @jwt.unauthorized_loader
    def missing_token(reason):
        return _unauthorized()

    @jwt.invalid_token_loader
    def invalid_token(reason):
        return _unauthorized()

    @jwt.expired_token_loader
    def expired_token(jwt_header, jwt_data):
        return _unauthorized()

    @jwt.revoked_token_loader
    def revoked_token(jwt_header, jwt_data):
        return _unauthorized()

    @jwt.user_lookup_error_loader
    def user_not_found(jwt_header, jwt_data):
        return _unauthorized()


def roles_required(*role_names):
    allowed = {Role(name) for name in role_names}

    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            if current_user.role not in allowed:
                abort(403)
            return view(*args, **kwargs)

        return wrapper

    return decorator