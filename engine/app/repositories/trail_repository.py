from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import joinedload, selectinload

from app.models import Trail, TrailStep
from app.repositories.base import BaseRepository, Page


@dataclass
class TrailFilters:
    """Filteri za pretragu staza. Svako polje je opciono i mogu da se kombinuju."""

    q: str | None = None
    massif_id: int | None = None
    difficulty: str | None = None
    trail_type: str | None = None
    author_id: int | None = None


# Dozvoljena sortiranja. Poslednji kriterijum je uvek id, da se staze ne bi
# ponavljale ili preskakale između dve strane kada dve staze imaju istu vrednost.
SORTS = {
    "newest": (Trail.created_at.desc(), Trail.id.desc()),
    "name": (Trail.name.asc(), Trail.id.asc()),
    "length": (Trail.length_km.asc(), Trail.id.asc()),
}
DEFAULT_SORT = "newest"


def _escape_like(text):
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class TrailRepository(BaseRepository[Trail]):
    model = Trail

    def image_public_ids_by_author(self, author_id):
        stmt = select(Trail.image_public_id).where(
            Trail.author_id == author_id,
            Trail.image_public_id.is_not(None),
        )
        return list(self.session.execute(stmt).scalars().all())

    def get_details(self, id):
        """Staza sa autorom, masivom i deonicama, ili None."""
        stmt = (
            select(Trail)
            .options(
                joinedload(Trail.author),
                joinedload(Trail.massif),
                selectinload(Trail.steps),
            )
            .where(Trail.id == id)
        )
        return self.session.execute(stmt).scalar_one_or_none()

    def search(self, filters=None, sort=DEFAULT_SORT, page=1, per_page=20) -> Page[Trail]:
        """Pretraga sa filterima i sortiranjem. Autor i masiv se učitavaju u istom upitu."""
        filters = filters or TrailFilters()
        if sort not in SORTS:
            raise ValueError(f"Nepoznato sortiranje: {sort}")

        stmt = select(Trail).options(joinedload(Trail.author), joinedload(Trail.massif))

        if filters.q and filters.q.strip():
            pattern = f"%{_escape_like(filters.q.strip())}%"
            stmt = stmt.where(Trail.name.ilike(pattern, escape="\\"))
        if filters.massif_id is not None:
            stmt = stmt.where(Trail.massif_id == filters.massif_id)
        if filters.difficulty is not None:
            stmt = stmt.where(Trail.difficulty == filters.difficulty)
        if filters.trail_type is not None:
            stmt = stmt.where(Trail.trail_type == filters.trail_type)
        if filters.author_id is not None:
            stmt = stmt.where(Trail.author_id == filters.author_id)

        stmt = stmt.order_by(*SORTS[sort])
        return self.paginate(stmt, page=page, per_page=per_page)

    def replace_steps(self, trail, steps):
        """Zamenjuje sve deonice staze novim, redom kojim su date.

        `steps` je lista rečnika sa ključevima `title` i `description`. Redni brojevi
        se dodeljuju od 1. Stara lista se prvo isprazni i uradi se `flush`, jer bi
        direktna zamena upisala novu deonicu sa rednim brojem 1 pre nego što obriše
        staru i pukla na jedinstvenom paru (staza, redni broj).
        """
        trail.steps.clear()
        self.session.flush()

        trail.steps.extend(
            TrailStep(position=i, title=s["title"], description=s["description"])
            for i, s in enumerate(steps, start=1)
        )
        self.session.flush()
        return trail.steps
