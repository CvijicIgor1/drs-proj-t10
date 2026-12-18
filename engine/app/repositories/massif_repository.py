from sqlalchemy import func, select

from app.models import Massif
from app.repositories.base import BaseRepository


class MassifRepository(BaseRepository[Massif]):
    model = Massif

    def list_all(self):
        """Svi masivi, po nazivu."""
        stmt = select(Massif).order_by(Massif.name, Massif.id)
        return list(self.session.execute(stmt).scalars())

    def get_by_name(self, name):
        """Masiv po nazivu, bez obzira na velika i mala slova i razmake na krajevima."""
        stmt = select(Massif).where(func.lower(Massif.name) == name.strip().lower())
        return self.session.execute(stmt).scalar_one_or_none()
