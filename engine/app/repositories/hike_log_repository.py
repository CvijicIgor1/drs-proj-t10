"""Dnevnik prelazaka (#42): liste, rekord staze, najviši vrh i najposećeniji masiv."""
from sqlalchemy import func, select
from sqlalchemy.orm import joinedload

from app.models import HikeLog, Massif, Trail
from app.repositories.base import BaseRepository, Page


class HikeLogRepository(BaseRepository[HikeLog]):
    model = HikeLog

    def list_for_trail(self, trail_id, page=1, per_page=20) -> Page[HikeLog]:
        """Prelasci staze, najnoviji prvi, sa korisnikom učitanim u istom upitu."""
        stmt = (
            select(HikeLog)
            .options(joinedload(HikeLog.user))
            .where(HikeLog.trail_id == trail_id)
            .order_by(HikeLog.hiked_on.desc(), HikeLog.id.desc())
        )
        return self.paginate(stmt, page, per_page)

    def list_for_user(self, user_id, page=1, per_page=20) -> Page[HikeLog]:
        """Prelasci korisnika, najnoviji prvi, sa stazom učitanom u istom upitu."""
        stmt = (
            select(HikeLog)
            .options(joinedload(HikeLog.trail))
            .where(HikeLog.user_id == user_id)
            .order_by(HikeLog.hiked_on.desc(), HikeLog.id.desc())
        )
        return self.paginate(stmt, page, per_page)

    def record_for_trail(self, trail_id):
        """Najbrži prelazak staze, ili None ako prelazaka nema.

        Pri istom trajanju pobeđuje raniji datum, a zatim raniji upis. Računa se
        upitom, pa je tačan i posle izmene ili brisanja zapisa.
        """
        stmt = (
            select(HikeLog)
            .options(joinedload(HikeLog.user))
            .where(HikeLog.trail_id == trail_id)
            .order_by(HikeLog.duration_min, HikeLog.hiked_on, HikeLog.id)
            .limit(1)
        )
        return self.session.execute(stmt).scalar_one_or_none()

    def highest_peak_for_user(self, user_id):
        """Staza sa najvišim vrhom među onima koje je korisnik zabeležio, ili None.

        Računa se iz dnevnika, pa uključuje i tuđe staze, a ne one koje je
        korisnik objavio. Pri istoj visini odlučuje manji ID staze.
        """
        logged = select(HikeLog.trail_id).where(HikeLog.user_id == user_id)
        stmt = (
            select(Trail)
            .where(Trail.id.in_(logged))
            .order_by(Trail.peak_elevation_m.desc(), Trail.id)
            .limit(1)
        )
        return self.session.execute(stmt).scalar_one_or_none()

    def most_visited_massif(self):
        """(masiv, broj prelazaka) sa najviše prelazaka, ili None ako ih nema.

        Pri istom broju odlučuje naziv masiva, da bi rezultat uvek bio isti.
        """
        visits = func.count(HikeLog.id)
        stmt = (
            select(Massif, visits)
            .join(Trail, Trail.massif_id == Massif.id)
            .join(HikeLog, HikeLog.trail_id == Trail.id)
            .group_by(Massif.id)
            .order_by(visits.desc(), Massif.name)
            .limit(1)
        )
        row = self.session.execute(stmt).first()
        return None if row is None else (row[0], row[1])

    def image_public_ids_for_trail(self, trail_id):
        """public_id slika prelazaka staze, za brisanje sa Cloudinary-ja."""
        stmt = select(HikeLog.image_public_id).where(
            HikeLog.trail_id == trail_id, HikeLog.image_public_id.is_not(None)
        )
        return list(self.session.execute(stmt).scalars())

    def image_public_ids_for_user(self, user_id):
        """Slike prelazaka korisnika i prelazaka na njegovim stazama."""
        own_trails = select(Trail.id).where(Trail.author_id == user_id)
        stmt = select(HikeLog.image_public_id).where(
            (HikeLog.user_id == user_id) | HikeLog.trail_id.in_(own_trails),
            HikeLog.image_public_id.is_not(None),
        )
        return list(self.session.execute(stmt).scalars())
