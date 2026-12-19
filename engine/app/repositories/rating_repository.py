from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from app.models import Rating, Trail
from app.repositories.base import BaseRepository


class RatingRepository(BaseRepository[Rating]):
    model = Rating

    def upsert(self, user_id, trail_id, value):
        """Upisuje ocenu ili menja postojeću i vraća ocenu sa novom vrednošću.

        INSERT ... ON CONFLICT, da dva brza zahteva istog korisnika ne bi bacila
        IntegrityError. populate_existing osvežava objekat koji je možda već u
        sesiji, inače bi se vratila stara vrednost.
        """
        stmt = insert(Rating).values(user_id=user_id, trail_id=trail_id, value=value)
        stmt = stmt.on_conflict_do_update(
            index_elements=[Rating.user_id, Rating.trail_id],
            set_={"value": stmt.excluded.value, "updated_at": func.now()},
        ).returning(Rating)
        return self.session.execute(
            stmt, execution_options={"populate_existing": True}
        ).scalar_one()

    def get_for_user(self, user_id, trail_id):
        """Ocena korisnika za stazu, ili None."""
        stmt = select(Rating).where(Rating.user_id == user_id, Rating.trail_id == trail_id)
        return self.session.execute(stmt).scalar_one_or_none()

    def stats_for_trails(self, trail_ids):
        """Prosek i broj ocena za svaku traženu stazu, jednim upitom.

        Vraća {trail_id: {"average": Decimal | None, "count": int}}. Staze bez
        ocena imaju average None i count 0.
        """
        trail_ids = list(trail_ids)
        stats = {trail_id: {"average": None, "count": 0} for trail_id in trail_ids}
        if not trail_ids:
            return stats

        stmt = (
            select(Rating.trail_id, func.avg(Rating.value), func.count())
            .where(Rating.trail_id.in_(trail_ids))
            .group_by(Rating.trail_id)
        )
        for trail_id, average, total in self.session.execute(stmt):
            stats[trail_id] = {"average": average, "count": total}
        return stats

    def average_for_author(self, author_id):
        """Prosek svih ocena na svim stazama autora (ne prosek proseka), ili None."""
        stmt = (
            select(func.avg(Rating.value))
            .join(Trail, Trail.id == Rating.trail_id)
            .where(Trail.author_id == author_id)
        )
        return self.session.execute(stmt).scalar_one()
