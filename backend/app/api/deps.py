from dataclasses import dataclass

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import Forbidden, Unauthorized
from app.core.permissions import ALL_PERMISSIONS
from app.core.security import decode_token
from app.db.session import get_session, set_tenant
from app.models import Company, User

bearer = HTTPBearer(auto_error=False)


@dataclass
class Principal:
    user: User
    company: Company
    permissions: set[str]

    @property
    def company_id(self) -> str:
        return self.company.id

    def can(self, perm: str) -> bool:
        return perm in self.permissions


async def get_principal(creds: HTTPAuthorizationCredentials | None = Depends(bearer),
                        session: AsyncSession = Depends(get_session)) -> Principal:
    if not creds:
        raise Unauthorized("Not authenticated")
    claims = decode_token(creds.credentials, "access")
    user = await session.get(User, claims["sub"])
    # Token's tenant must match the user's tenant: a forged/mixed claim is rejected.
    if not user or not user.is_active or user.company_id != claims["cid"]:
        raise Unauthorized("Invalid session")
    company = await session.get(Company, user.company_id)
    if not company or not company.is_active:
        raise Unauthorized("Company disabled")
    await set_tenant(session, company.id)  # feeds PostgreSQL RLS (second isolation barrier)
    perms = {p.permission for r in user.roles for p in r.permissions}
    if user.is_superadmin:
        perms = set(ALL_PERMISSIONS)
    return Principal(user, company, perms)


def require(permission: str):
    async def _dep(p: Principal = Depends(get_principal)) -> Principal:
        if not p.can(permission):
            raise Forbidden(f"Missing permission: {permission}")
        return p

    return _dep
