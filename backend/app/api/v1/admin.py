from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import Principal, require
from app.core.permissions import ACTIONS, ALL_PERMISSIONS, RESOURCES
from app.db.repository import TenantRepository
from app.db.session import get_session
from app.models import AuditLog, Branch, Company, Role, User
from app.schemas.common import Page
from app.schemas.core import (AuditOut, BranchIn, BranchOut, CompanyOut, CompanyUpdate, RoleIn, RoleOut,
                              UserCreate, UserOut, UserUpdate)
from app.services import admin as svc
from app.services.audit import audit

router = APIRouter()


class _AuditRepo(TenantRepository[AuditLog]):
    model = AuditLog


# ---- users
@router.get("/users", response_model=Page[UserOut], tags=["users"])
async def list_users(page: int = Query(1, ge=1), page_size: int = Query(25, ge=1, le=100), q: str | None = None,
                     active: bool | None = None, p: Principal = Depends(require("users:view")),
                     s: AsyncSession = Depends(get_session)):
    items, total = await svc.list_users(s, p, page, page_size, q, active)
    return Page(items=items, total=total, page=page, page_size=page_size)


@router.post("/users", response_model=UserOut, status_code=201, tags=["users"])
async def create_user(data: UserCreate, p: Principal = Depends(require("users:create")),
                      s: AsyncSession = Depends(get_session)):
    return await svc.create_user(s, p, data)


@router.patch("/users/{user_id}", response_model=UserOut, tags=["users"])
async def update_user(user_id: str, data: UserUpdate, p: Principal = Depends(require("users:edit")),
                      s: AsyncSession = Depends(get_session)):
    return await svc.update_user(s, p, user_id, data)


# ---- roles
@router.get("/roles", response_model=list[RoleOut], tags=["roles"])
async def list_roles(p: Principal = Depends(require("roles:view")), s: AsyncSession = Depends(get_session)):
    items, _ = await svc.RoleRepo(s, p.company_id).page(page=1, page_size=200, order_by=Role.name)
    return items


@router.post("/roles", response_model=RoleOut, status_code=201, tags=["roles"])
async def create_role(data: RoleIn, p: Principal = Depends(require("roles:create")), s: AsyncSession = Depends(get_session)):
    return await svc.create_role(s, p, data)


@router.put("/roles/{role_id}", response_model=RoleOut, tags=["roles"])
async def update_role(role_id: str, data: RoleIn, p: Principal = Depends(require("roles:edit")),
                      s: AsyncSession = Depends(get_session)):
    return await svc.update_role(s, p, role_id, data)


@router.delete("/roles/{role_id}", status_code=204, tags=["roles"])
async def delete_role(role_id: str, p: Principal = Depends(require("roles:delete")), s: AsyncSession = Depends(get_session)):
    await svc.delete_role(s, p, role_id)


@router.get("/permissions", tags=["roles"])
async def permissions(_: Principal = Depends(require("roles:view"))):
    return {"resources": RESOURCES, "actions": ACTIONS, "all": ALL_PERMISSIONS}


# ---- branches & company
@router.get("/branches", response_model=list[BranchOut], tags=["company"])
async def list_branches(p: Principal = Depends(require("company:view")), s: AsyncSession = Depends(get_session)):
    items, _ = await svc.BranchRepo(s, p.company_id).page(page=1, page_size=200, order_by=Branch.code)
    return items


@router.post("/branches", response_model=BranchOut, status_code=201, tags=["company"])
async def create_branch(data: BranchIn, p: Principal = Depends(require("company:edit")), s: AsyncSession = Depends(get_session)):
    return await svc.create_branch(s, p, data)


@router.get("/company", response_model=CompanyOut, tags=["company"])
async def get_company(p: Principal = Depends(require("company:view"))):
    return p.company


@router.patch("/company", response_model=CompanyOut, tags=["company"])
async def update_company(data: CompanyUpdate, p: Principal = Depends(require("company:edit")),
                         s: AsyncSession = Depends(get_session)):
    company = await s.get(Company, p.company_id)
    changes = data.model_dump(exclude_unset=True, exclude_none=True)
    if "enabled_modules" in changes:
        # A tenant may only enable modules its plan allows.
        from app.models import Plan
        plan = await s.get(Plan, company.plan_id) if company.plan_id else None
        allowed = set(plan.modules) if plan else set(RESOURCES)
        bad = [m for m in changes["enabled_modules"] if m not in allowed]
        if bad:
            from app.core.exceptions import Forbidden
            raise Forbidden("Modules not in plan", bad)
    for k, v in changes.items():
        setattr(company, k, v)
    await s.flush()
    await audit(s, p.company_id, p.user.id, "company.update", "company", company.id, {"fields": list(changes)})
    return company


# ---- audit
@router.get("/audit-logs", response_model=Page[AuditOut], tags=["audit"])
async def audit_logs(page: int = Query(1, ge=1), page_size: int = Query(25, ge=1, le=100), action: str | None = None,
                     p: Principal = Depends(require("audit:view")), s: AsyncSession = Depends(get_session)):
    where = [AuditLog.action == action] if action else []
    items, total = await _AuditRepo(s, p.company_id).page(page=page, page_size=page_size, where=where,
                                                          order_by=AuditLog.created_at.desc())
    return Page(items=items, total=total, page=page, page_size=page_size)
