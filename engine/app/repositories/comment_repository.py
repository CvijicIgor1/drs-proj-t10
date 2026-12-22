from sqlalchemy import or_, select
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

    def image_public_ids(self, trail_id):
        """public_id svih slika u komentarima staze, za brisanje sa Cloudinary-ja."""
        stmt = select(Comment.image_public_id).where(
            Comment.trail_id == trail_id, Comment.image_public_id.is_not(None)
        )
        return list(self.session.execute(stmt).scalars())

    def image_public_ids_for_user(self, user_id):
        """Slike komentara korisnika i komentara na njegovim stazama."""
        stmt = (
            select(Comment.image_public_id)
            .join(Comment.trail)
            .where(
                or_(Comment.user_id == user_id, Comment.trail.has(author_id=user_id)),
                Comment.image_public_id.is_not(None),
            )
        )
        return list(self.session.execute(stmt).scalars())
