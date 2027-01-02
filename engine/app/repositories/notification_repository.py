"""Obaveštenja (#42). Pravi ih #20 (novi prelazak) i #29 (nevreme)."""
from sqlalchemy import func, insert, select, update

from app.models import Notification
from app.repositories.base import BaseRepository, Page


class NotificationRepository(BaseRepository[Notification]):
    model = Notification

    def create_many(self, user_ids, type, message, trail_id=None):
        """Isto obaveštenje za više korisnika, jednim upitom. Vraća napravljena obaveštenja.

        Za praznu listu ne radi ništa i vraća praznu listu.
        """
        rows = [
            {"user_id": user_id, "trail_id": trail_id, "type": type, "message": message}
            for user_id in dict.fromkeys(user_ids)  # bez duplikata, redosled ostaje
        ]
        if not rows:
            return []
        stmt = insert(Notification).values(rows).returning(Notification)
        return list(self.session.execute(stmt).scalars())

    def list_for_user(self, user_id, page=1, per_page=20) -> Page[Notification]:
        """Obaveštenja korisnika, najnovija prva."""
        stmt = (
            select(Notification)
            .where(Notification.user_id == user_id)
            .order_by(Notification.created_at.desc(), Notification.id.desc())
        )
        return self.paginate(stmt, page, per_page)

    def unread_count(self, user_id):
        stmt = select(func.count()).where(
            Notification.user_id == user_id, Notification.is_read.is_(False)
        )
        return self.session.execute(stmt).scalar_one()

    def get_for_user(self, id, user_id):
        """Obaveštenje samo ako pripada korisniku. Tuđe vraća None, kao i nepostojeće."""
        stmt = select(Notification).where(Notification.id == id, Notification.user_id == user_id)
        return self.session.execute(stmt).scalar_one_or_none()

    def mark_all_read(self, user_id):
        """Označava sva nepročitana obaveštenja korisnika. Vraća koliko ih je promenjeno."""
        stmt = (
            update(Notification)
            .where(Notification.user_id == user_id, Notification.is_read.is_(False))
            .values(is_read=True)
            .execution_options(synchronize_session="fetch")
        )
        return self.session.execute(stmt).rowcount
