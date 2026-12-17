from flask import Blueprint, jsonify

from ..services.health import check_services

health_bp = Blueprint('health', __name__)

@health_bp.get("/health")
def health():
    services = check_services()
    unavailable = {
        name: "Nije dostupan."
        for name, available in services.items() if not available
    }

    if unavailable:
        return jsonify(error = {
            "code": "service_unavailable",
            "message": "Neki servisi nisu dostupni.",
            "fields": unavailable,
        }), 503

    return jsonify(status="ok"), 200