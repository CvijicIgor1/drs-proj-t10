from sqlalchemy import func, or_, select

from ..models.users import Role, User
from .base import BaseRepository, Page


class UserRepository(BaseRepository[User]):
    model = User

    def get_by_email(self, email):
        stmt = select(User).where(User.email == email.strip().lower())
        return self.session.execute(stmt).scalar_one_or_none()

    def email_exists(self, email, exclude_id=None):
        stmt = select(User.id).where(User.email == email.strip().lower())
        if exclude_id is not None:
            stmt = stmt.where(User.id != exclude_id)
        return self.session.execute(stmt.limit(1)).first() is not None

    def search(self, q=None, role=None, page=1, per_page=20) -> Page[User]:
        stmt = select(User)
        if q and q.strip():
            q = q.strip()
            stmt = stmt.where(or_(
                User.first_name.icontains(q, autoescape=True),
                User.last_name.icontains(q, autoescape=True),
                User.email.icontains(q, autoescape=True),
            ))
        if role is not None:
            stmt = stmt.where(User.role == role)
        return self.paginate(stmt.order_by(User.id), page, per_page)

    def count_by_role(self):
        counts = {role: 0 for role in Role}
        rows = self.session.execute(
            select(User.role, func.count()).group_by(User.role)
        ).all()
        for role, total in rows:
            counts[role] = total
        return counts