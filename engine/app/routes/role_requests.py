from flask import Blueprint, jsonify
from flask_jwt_extended import current_user, jwt_required

from ..schemas.role_requests import RoleRequestSchema
from ..services import role_request_service
from ..utils.auth import roles_required

role_requests_bp = Blueprint("role_requests", __name__)


@role_requests_bp.post("/role-requests")
@roles_required("planinar")
def submit_role_request():
    role_request = role_request_service.submit_request(current_user)
    return jsonify(RoleRequestSchema().dump(role_request)), 201


@role_requests_bp.get("/role-requests/me")
@jwt_required()
def list_my_role_requests():
    requests = role_request_service.list_user_requests(current_user.id)
    return jsonify(items=RoleRequestSchema(many=True).dump(requests))
