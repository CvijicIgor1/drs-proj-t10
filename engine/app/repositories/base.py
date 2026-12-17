from dataclasses import dataclass
from typing import Generic, TypeVar

from sqlalchemy import func, select

from ..extensions import db

T = TypeVar("T")

@dataclass
class Page(Generic[T]):
    items: list[T]
    total: int
    page: int
    per_page: int

class BaseRepository(Generic[T]):
    model: type[T]

    def __init__(self, session=None):
        self.session = session if session is not None else db.session

    def get(self, id):
        return self.session.get(self.model, id)

    def add(self, entity):
        self.session.add(entity)
        self.session.flush()
        return entity

    def delete(self, entity):
        self.session.delete(entity)
        self.session.flush()

    def count(self):
        stmt = select(func.count()).select_from(self.model)
        return self.session.execute(stmt).scalar_one()

    def paginate(self, stmt, page=1, per_page=20) -> Page[T]:
        if page < 1 or per_page < 1:
            raise ValueError("page i per_page moraju biti veći od nule")

        count_stmt = select(func.count()).select_from(stmt.order_by(None).subquery())
        total = self.session.execute(count_stmt).scalar_one()

        offset = (page - 1) * per_page
        page_stmt = stmt.limit(per_page).offset(offset)
        items = list(self.session.execute(page_stmt).scalars().all())

        return Page(items=items, total=total, page=page, per_page=per_page)