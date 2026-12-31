import re
from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import Conflict, Unauthorized
from app.core.permissions import DEFAULT_ROLES, RESOURCES
from app.core.security import (create_access_token, create_refresh_token, decode_token, hash_password,
                               hash_token, verify_password)
from app.db.base import new_id
from app.db.session import set_tenant
from app.models import Company, Plan, RefreshToken, Role, RolePermission, User
from app.schemas.core import RegisterCompany
from app.services.audit import audit

# Constant-time defence against user enumeration by timing.
_DUMMY_HASH = hash_password("Dummy-password-1")


async def _default_plan(session: AsyncSession) -> Plan:
    plan = (await session.execute(select(Plan).where(Plan.code == "starter"))).scalar_one_or_none()
    if not plan:
        plan = Plan(code="starter", name="Starter", max_users=10, max_branches=3, modules=RESOURCES)
        session.add(plan)
        await session.flush()
    return plan


def _slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:60] or "company"


async def register_company(session: AsyncSession, data: RegisterCompany) -> Company:
    email = data.email.lower()
    if (await session.execute(select(User.id).where(User.email == email))).first():
        raise Conflict("Email already registered")
    plan = await _default_plan(session)
    base = _slugify(data.company_name)
    slug = base
    if (await session.execute(select(Company.id).where(Company.slug == slug))).first():
        slug = f"{base}-{new_id()[:6]}"
    company = Company(name=data.company_name, slug=slug, plan_id=plan.id, base_currency=data.base_currency.upper(),
                      currencies=[data.base_currency.upper()], enabled_modules=list(plan.modules))
    session.add(company)
    await session.flush()
    await set_tenant(session, company.id)

    roles: dict[str, Role] = {}
    for name, perms in DEFAULT_ROLES.items():
        if name == "Super Admin":  # platform-level role, not seeded per tenant
            continue
        role = Role(company_id=company.id, name=name, is_system=True,
                    permissions=[RolePermission(permission=p) for p in perms])
        session.add(role)
        roles[name] = role
    await session.flush()

    admin = User(company_id=company.id, email=email, full_name=data.admin_name,
                 password_hash=hash_password(data.password), roles=[roles["Company Admin"]])
    session.add(admin)
    await session.flush()
    await audit(session, company.id, admin.id, "company.register", "company", company.id, {"name": company.name})
    return company


async def _issue(session: AsyncSession, user: User, family: str | None = None) -> dict:
    family = family or new_id()
    token, _, exp = create_refresh_token(user.id, user.company_id, family)
    session.add(RefreshToken(user_id=user.id, family=family, token_hash=hash_token(token), expires_at=exp))
    await session.flush()
    return {"access_token": create_access_token(user.id, user.company_id), "refresh_token": token}


async def login(session: AsyncSession, email: str, password: str) -> dict:
    user = (await session.execute(select(User).where(User.email == email.lower()))).scalar_one_or_none()
    ok = verify_password(password, user.password_hash if user else _DUMMY_HASH)
    if not user or not ok or not user.is_active:
        raise Unauthorized("Invalid credentials")
    await set_tenant(session, user.company_id)
    tokens = await _issue(session, user)
    await audit(session, user.company_id, user.id, "auth.login", "user", user.id)
    return tokens


async def refresh(session: AsyncSession, token: str) -> dict:
    claims = decode_token(token, "refresh")
    row = (await session.execute(
        select(RefreshToken).where(RefreshToken.token_hash == hash_token(token)))).scalar_one_or_none()
    if row is None:
        raise Unauthorized("Unknown refresh token")
    if row.revoked:
        # Reuse of a rotated token: assume theft and kill the whole family.
        await session.execute(update(RefreshToken).where(RefreshToken.family == row.family).values(revoked=True))
        await session.commit()  # must persist even though we raise
        raise Unauthorized("Refresh token reuse detected; session revoked")
    user = await session.get(User, claims["sub"])
    if not user or not user.is_active:
        raise Unauthorized("User inactive")
    row.revoked = True
    return await _issue(session, user, row.family)


async def logout(session: AsyncSession, token: str) -> None:
    try:
        decode_token(token, "refresh")
    except Unauthorized:
        return
    row = (await session.execute(
        select(RefreshToken).where(RefreshToken.token_hash == hash_token(token)))).scalar_one_or_none()
    if row:
        await session.execute(update(RefreshToken).where(RefreshToken.family == row.family).values(revoked=True))
