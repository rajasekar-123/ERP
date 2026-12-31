from typing import Generic, TypeVar

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import TenantMixin

T = TypeVar("T")


class TenantRepository(Generic[T]):
    """Every query is scoped to company_id. This is the application-level isolation barrier:
    there is deliberately no method that reads or writes without the tenant filter."""

    model: type[T]

    def __init__(self, session: AsyncSession, company_id: str):
        if not issubclass(self.model, TenantMixin):
            raise TypeError(f"{self.model.__name__} is not tenant-owned")
        self.session = session
        self.company_id = company_id

    def _scoped(self):
        return select(self.model).where(self.model.company_id == self.company_id)

    async def get(self, id: str) -> T | None:
        return (await self.session.execute(self._scoped().where(self.model.id == id))).scalar_one_or_none()

    async def add(self, **values) -> T:
        values.pop("company_id", None)  # callers can never choose the tenant
        obj = self.model(company_id=self.company_id, **values)
        self.session.add(obj)
        await self.session.flush()
        return obj

    async def delete(self, obj: T) -> None:
        assert obj.company_id == self.company_id
        await self.session.delete(obj)
        await self.session.flush()

    async def page(self, *, page: int = 1, page_size: int = 25, where=(), order_by=None) -> tuple[list[T], int]:
        q = self._scoped()
        for w in where:
            q = q.where(w)
        total = (await self.session.execute(select(func.count()).select_from(q.subquery()))).scalar_one()
        if order_by is not None:
            q = q.order_by(order_by)
        q = q.limit(page_size).offset((page - 1) * page_size)
        return list((await self.session.execute(q)).scalars()), total
