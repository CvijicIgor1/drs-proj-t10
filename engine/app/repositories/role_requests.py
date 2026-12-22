from sqlalchemy import select

from ..models.users import RoleRequest, RoleRequestStatus
from .base import BaseRepository, Page


class RoleRequestRepository(BaseRepository[RoleRequest]):
    model = RoleRequest

    def get_pending_for_user(self, user_id):
        stmt = select(RoleRequest).where(
            RoleRequest.user_id == user_id,
            RoleRequest.status == RoleRequestStatus.NA_CEKANJU,
        )
        return self.session.execute(stmt).scalar_one_or_none()

    def list_for_user(self, user_id):
        stmt = (
            select(RoleRequest)
            .where(RoleRequest.user_id == user_id)
            .order_by(RoleRequest.created_at.desc(), RoleRequest.id.desc())
        )
        return list(self.session.execute(stmt).scalars().all())

    def list_by_status(self, status=None, page=1, per_page=20) -> Page[RoleRequest]:
        stmt = select(RoleRequest)
        if status is not None:
            stmt = stmt.where(RoleRequest.status == status)
        stmt = stmt.order_by(RoleRequest.created_at.desc(), RoleRequest.id.desc())
        return self.paginate(stmt, page, per_page)

    def get_for_update(self, id):
        stmt = select(RoleRequest).where(RoleRequest.id == id).with_for_update()
        return self.session.execute(stmt).scalar_one_or_none()
