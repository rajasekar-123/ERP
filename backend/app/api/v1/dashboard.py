from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import Principal, require
from app.db.session import get_session
from app.models import AuditLog, Branch, Role, User
from app.schemas.core import AuditOut

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


async def _count(s, model, company_id, *extra):
    q = select(func.count()).select_from(model).where(model.company_id == company_id, *extra)
    return (await s.execute(q)).scalar_one()


@router.get("/summary")
async def summary(p: Principal = Depends(require("dashboard:view")), s: AsyncSession = Depends(get_session)):
    """Only real, tenant-scoped data. Revenue/expense/inventory KPIs are added with their modules
    (Phase 2+); until then they are absent rather than faked."""
    cid = p.company_id
    out = {
        "company": p.company.name,
        "currency": p.company.base_currency,
        "users": {"total": await _count(s, User, cid), "active": await _count(s, User, cid, User.is_active.is_(True))},
        "branches": await _count(s, Branch, cid),
        "roles": await _count(s, Role, cid),
        "available_kpis": [],
        "recent_activity": [],
    }
    if p.can("audit:view"):
        rows = (await s.execute(select(AuditLog).where(AuditLog.company_id == cid)
                                .order_by(AuditLog.created_at.desc()).limit(10))).scalars()
        out["recent_activity"] = [AuditOut.model_validate(r).model_dump(mode="json") for r in rows]
    return out
