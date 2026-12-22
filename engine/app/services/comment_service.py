"""Komentari na stazama i imejl autoru staze (#17)."""
from flask import abort, current_app

from ..models import Comment
from ..repositories.comment_repository import CommentRepository
from ..repositories.trail_repository import TrailRepository
from ..utils.db import transaction
from . import storage
from .email_service import enqueue_email


class CommentService:
    def __init__(self):
        self.trails = TrailRepository()
        self.comments = CommentRepository()

    def get_trail(self, trail_id):
        trail = self.trails.get(trail_id)
        if trail is None:
            abort(404, description={"message": "Staza ne postoji."})
        return trail

    def list_for_trail(self, trail_id, page, per_page):
        self.get_trail(trail_id)
        return self.comments.list_for_trail(trail_id, page, per_page)

    def create(self, user, trail_id, data, image=None):
        trail = self.get_trail(trail_id)

        url = public_id = None
        if image is not None:
            url, public_id = storage.upload_image(image, storage.COMMENTS_FOLDER)

        comment = Comment(
            user=user, trail=trail, title=data["title"], body=data["body"],
            image_url=url, image_public_id=public_id,
        )
        try:
            with transaction():
                self.comments.add(comment)
        except Exception:
            # Upis nije uspeo, pa otpremljena slika ne pripada nijednom komentaru
            storage.delete_image(public_id)
            raise

        if trail.author_id != user.id:
            self._notify_author(trail, user, comment)
        return comment

    @staticmethod
    def _notify_author(trail, commenter, comment):
        """Imejl ide kroz RQ, pa nedostupan imejl server ne obara zahtev."""
        client_url = current_app.config["CLIENT_URL"].split(",")[0].strip().rstrip("/")
        enqueue_email(
            trail.author.email,
            f"Novi komentar na stazi {trail.name}",
            "trail_comment",
            author_first_name=trail.author.first_name,
            commenter_name=f"{commenter.first_name} {commenter.last_name}",
            trail_name=trail.name,
            trail_url=f"{client_url}/staze/{trail.id}",
            comment_title=comment.title,
            comment_body=comment.body,
        )
