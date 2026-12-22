import logging
from datetime import UTC, datetime

from flask import abort
from sqlalchemy.exc import IntegrityError

from ..models.users import Role, RoleRequest, RoleRequestStatus
from ..repositories.role_requests import RoleRequestRepository
from ..repositories.users import UserRepository
from ..utils.db import transaction
from ..sockets.events import notify_admins, notify_user
from .email_service import enqueue_email

logger = logging.getLogger(__name__)


def _conflict(message):
    abort(409, description={"message": message})


def submit_request(user):
    requests = RoleRequestRepository()
    if requests.get_pending_for_user(user.id) is not None:
        _conflict("Već imate zahtev za ulogu autora na čekanju.")

    request = RoleRequest(user_id=user.id)
    try:
        with transaction():
            requests.add(request)
    except IntegrityError:
        # Pokriva paralelne zahteve koji se takmiče za delimični unique indeks.
        _conflict("Već imate zahtev za ulogu autora na čekanju.")

    payload = {
        "id": request.id,
        "user_id": user.id,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "status": request.status.value,
        "created_at": request.created_at.isoformat(),
    }
    try:
        notify_admins("role_request:new", payload)
    except Exception:
        logger.exception("Nije moguće poslati Socket.IO događaj za novi zahtev")
    return request


def list_user_requests(user_id):
    return RoleRequestRepository().list_for_user(user_id)


def list_requests(status, page, per_page):
    return RoleRequestRepository().list_by_status(status, page, per_page)


def decide_request(request_id, admin, approve, reason=None):
    requests = RoleRequestRepository()
    users = UserRepository()

    with transaction():
        role_request = requests.get_for_update(request_id)
        if role_request is None:
            abort(404, description={"message": "Zahtev ne postoji."})
        if role_request.status is not RoleRequestStatus.NA_CEKANJU:
            _conflict("O ovom zahtevu je već odlučeno.")

        user = users.get(role_request.user_id)
        if user is None:
            # FK CASCADE u bazi ovo normalno sprečava.
            abort(404, description={"message": "Korisnik koji je poslao zahtev ne postoji."})

        role_request.status = (
            RoleRequestStatus.ODOBREN if approve else RoleRequestStatus.ODBIJEN
        )
        role_request.decided_by = admin.id
        role_request.decided_at = datetime.now(UTC)
        role_request.rejection_reason = None if approve else reason
        if approve:
            user.role = Role.AUTOR

        recipient = user.email
        first_name = user.first_name
        event_payload = {
            "id": role_request.id,
            "status": role_request.status.value,
            "reason": role_request.rejection_reason,
        }

    if approve:
        subject = "Zahtev za ulogu autora je odobren"
        template = "role_request_approved"
        email_data = {"first_name": first_name}
    else:
        subject = "Zahtev za ulogu autora je odbijen"
        template = "role_request_rejected"
        email_data = {"first_name": first_name, "reason": reason}

    enqueue_email(recipient, subject, template, **email_data)
    try:
        notify_user(role_request.user_id, "role_request:decided", event_payload)
    except Exception:
        logger.exception("Nije moguće poslati Socket.IO događaj o odluci")
    return role_request


def list_users(query, role, page, per_page):
    return UserRepository().search(q=query, role=role, page=page, per_page=per_page)


def delete_user(admin, user_id):
    if admin.id == user_id:
        _conflict("Ne možete da obrišete sopstveni nalog.")

    users = UserRepository()
    user = users.get(user_id)
    if user is None:
        abort(404, description={"message": "Korisnik ne postoji."})

    from ..repositories.trail_repository import TrailRepository
    from ..repositories.comment_repository import CommentRepository
    from . import storage

    public_ids = [user.image_public_id]
    public_ids.extend(TrailRepository().image_public_ids_by_author(user_id))
    public_ids.extend(CommentRepository().image_public_ids_for_user(user_id))

    with transaction():
        users.delete(user)

    storage.enqueue_image_deletions(public_ids)
