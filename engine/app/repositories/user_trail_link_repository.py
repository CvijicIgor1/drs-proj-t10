from typing import TypeVar

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import joinedload

from app.models import Favorite, Follow, Trail
from app.repositories.base import BaseRepository, Page

T = TypeVar("T")


class UserTrailLinkRepository(BaseRepository[T]):
    """Zajedničke metode za tabele sa parom (user_id, trail_id) kao primarnim ključem.

    Model zadaje podklasa (Favorite ili Follow). link i unlink mogu da se ponove
    bez greške i bez duplikata.
    """

    def link(self, user_id, trail_id):
        """Povezuje korisnika i stazu. Vraća True ako je veza nova, False ako je već postojala."""
        stmt = (
            insert(self.model)
            .values(user_id=user_id, trail_id=trail_id)
            .on_conflict_do_nothing(index_elements=[self.model.user_id, self.model.trail_id])
        )
        return self.session.execute(stmt).rowcount > 0

    def unlink(self, user_id, trail_id):
        """Uklanja vezu. Vraća True ako je veza postojala."""
        stmt = delete(self.model).where(
            self.model.user_id == user_id, self.model.trail_id == trail_id
        )
        return self.session.execute(stmt).rowcount > 0

    def is_linked(self, user_id, trail_id):
        stmt = select(self.model.user_id).where(
            self.model.user_id == user_id, self.model.trail_id == trail_id
        )
        return self.session.execute(stmt.limit(1)).first() is not None

    def list_trails(self, user_id, page=1, per_page=20) -> Page[Trail]:
        """Staze korisnika, poslednje dodate prve. Autor i masiv se učitavaju u istom upitu."""
        stmt = (
            select(Trail)
            .join(self.model, self.model.trail_id == Trail.id)
            .where(self.model.user_id == user_id)
            .options(joinedload(Trail.author), joinedload(Trail.massif))
            .order_by(self.model.created_at.desc(), Trail.id.desc())
        )
        return self.paginate(stmt, page, per_page)


class FavoriteRepository(UserTrailLinkRepository[Favorite]):
    model = Favorite

    def counts_for_trails(self, trail_ids):
        """{trail_id: broj korisnika koji je imaju u omiljenim}, jednim upitom, sa nulama."""
        trail_ids = list(trail_ids)
        counts = {trail_id: 0 for trail_id in trail_ids}
        if not trail_ids:
            return counts

        stmt = (
            select(Favorite.trail_id, func.count())
            .where(Favorite.trail_id.in_(trail_ids))
            .group_by(Favorite.trail_id)
        )
        for trail_id, total in self.session.execute(stmt):
            counts[trail_id] = total
        return counts


class FollowRepository(UserTrailLinkRepository[Follow]):
    model = Follow

    def follower_ids(self, trail_id):
        """ID-jevi korisnika koji prate stazu (obaveštenja u #20 i #29)."""
        stmt = select(Follow.user_id).where(Follow.trail_id == trail_id).order_by(Follow.user_id)
        return list(self.session.execute(stmt).scalars())

    def trails_with_followers(self):
        """Staze koje prati bar jedan korisnik, po id-ju (provera nevremena u #29).

        Vraća objekte Trail, jer provera traži koordinate vrha.
        """
        stmt = (
            select(Trail)
            .where(Trail.id.in_(select(Follow.trail_id)))
            .order_by(Trail.id)
        )
        return list(self.session.execute(stmt).scalars())
