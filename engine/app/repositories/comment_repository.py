from sqlalchemy import select
from sqlalchemy.orm import joinedload

from app.models import Comment
from app.repositories.base import BaseRepository, Page


class CommentRepository(BaseRepository[Comment]):
    model = Comment

    def list_for_trail(self, trail_id, page=1, per_page=20) -> Page[Comment]:
        """Komentari staze, najnoviji prvi, sa korisnikom učitanim u istom upitu."""
        stmt = (
            select(Comment)
            .options(joinedload(Comment.user))
            .where(Comment.trail_id == trail_id)
            .order_by(Comment.created_at.desc(), Comment.id.desc())
        )
        return self.paginate(stmt, page, per_page)
