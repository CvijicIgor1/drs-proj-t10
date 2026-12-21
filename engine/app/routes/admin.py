from flask import Blueprint, jsonify, request
from flask_jwt_extended import current_user

from ..schemas.role_requests import (
    AdminUserQuerySchema,
    AdminUserSchema,
    RejectRoleRequestSchema,
    RoleRequestQuerySchema,
    RoleRequestSchema,
)
from ..services import role_request_service
from ..utils.auth import roles_required
from ..utils.pagination import page_to_dict, pagination_params
from ..utils.validation import load_body

admin_bp = Blueprint("admin", __name__)


@admin_bp.get("/role-requests")
@roles_required("administrator")
def list_role_requests():
    page, per_page = pagination_params()
    query = RoleRequestQuerySchema().load(request.args.to_dict())
    result = role_request_service.list_requests(query["status"], page, per_page)
    return jsonify(page_to_dict(result, RoleRequestSchema()))


@admin_bp.post("/role-requests/<int:request_id>/approve")
@roles_required("administrator")
def approve_role_request(request_id):
    role_request = role_request_service.decide_request(
        request_id, current_user._get_current_object(), approve=True
    )
    return jsonify(RoleRequestSchema().dump(role_request))


@admin_bp.post("/role-requests/<int:request_id>/reject")
@roles_required("administrator")
def reject_role_request(request_id):
    data, _ = load_body(RejectRoleRequestSchema())
    role_request = role_request_service.decide_request(
        request_id,
        current_user._get_current_object(),
        approve=False,
        reason=data["reason"],
    )
    return jsonify(RoleRequestSchema().dump(role_request))


@admin_bp.get("/users")
@roles_required("administrator")
def list_users():
    page, per_page = pagination_params()
    query = AdminUserQuerySchema().load(request.args.to_dict())
    result = role_request_service.list_users(
        query["q"], query["role"], page, per_page
    )
    return jsonify(page_to_dict(result, AdminUserSchema()))


@admin_bp.delete("/users/<int:user_id>")
@roles_required("administrator")
def delete_user(user_id):
    role_request_service.delete_user(current_user._get_current_object(), user_id)
    return "", 204
