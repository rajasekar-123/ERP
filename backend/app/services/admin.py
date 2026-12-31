"""Users, roles, branches, company settings. All data access goes through TenantRepository."""
from sqlalchemy import func, or_, select

from app.api.deps import Principal
from app.core.exceptions import Conflict, Forbidden, NotFound
from app.core.permissions import ALL_PERMISSIONS
from app.core.security import hash_password
from app.db.repository import TenantRepository
from app.models import Branch, Plan, Role, RolePermission, User
from app.services.audit import audit


class RoleRepo(TenantRepository[Role]):
    model = Role


class UserRepo(TenantRepository[User]):
    model = User


class BranchRepo(TenantRepository[Branch]):
    model = Branch


def _check_grantable(p: Principal, perms: list[str]) -> None:
    """No privilege escalation: you can only hand out permissions you hold."""
    unknown = [x for x in perms if x not in ALL_PERMISSIONS]
    if unknown:
        raise Conflict("Unknown permissions", unknown)
    missing = [x for x in perms if x not in p.permissions]
    if missing:
        raise Forbidden("Cannot grant permissions you do not hold", missing)


async def _roles_for(session, p: Principal, role_ids: list[str]) -> list[Role]:
    repo = RoleRepo(session, p.company_id)
    roles = []
    for rid in role_ids:
        r = await repo.get(rid)
        if not r:
            raise NotFound(f"Role {rid} not found")
        _check_grantable(p, [x.permission for x in r.permissions])
        roles.append(r)
    return roles


# ---- users
async def list_users(session, p, page, page_size, q=None, active=None):
    where = []
    if q:
        like = f"%{q.lower()}%"
        where += [or_(func.lower(User.email).like(like), func.lower(User.full_name).like(like))]
    if active is not None:
        where.append(User.is_active == active)
    return await UserRepo(session, p.company_id).page(page=page, page_size=page_size, where=where,
                                                      order_by=User.created_at.desc())


async def create_user(session, p: Principal, data) -> User:
    plan = await session.get(Plan, p.company.plan_id) if p.company.plan_id else None
    if plan:
        n = (await session.execute(select(func.count()).select_from(User).where(
            User.company_id == p.company_id, User.is_active.is_(True)))).scalar_one()
        if n >= plan.max_users:
            raise Forbidden(f"Plan limit reached: {plan.max_users} active users")
    email = data.email.lower()
    if (await session.execute(select(User.id).where(User.email == email))).first():
        raise Conflict("Email already registered")
    roles = await _roles_for(session, p, data.role_ids)
    if data.branch_id and not await BranchRepo(session, p.company_id).get(data.branch_id):
        raise NotFound("Branch not found")
    user = await UserRepo(session, p.company_id).add(
        email=email, full_name=data.full_name, password_hash=hash_password(data.password),
        branch_id=data.branch_id, roles=roles)
    await audit(session, p.company_id, p.user.id, "user.create", "user", user.id,
                {"email": email, "roles": [r.name for r in roles]})
    return user


async def update_user(session, p: Principal, user_id: str, data) -> User:
    user = await UserRepo(session, p.company_id).get(user_id)
    if not user:
        raise NotFound("User not found")
    changes = {}
    if data.is_active is False and user.id == p.user.id:
        raise Conflict("You cannot deactivate yourself")
    if data.full_name is not None:
        user.full_name = data.full_name; changes["full_name"] = data.full_name
    if data.is_active is not None:
        user.is_active = data.is_active; changes["is_active"] = data.is_active
    if data.branch_id is not None:
        if not await BranchRepo(session, p.company_id).get(data.branch_id):
            raise NotFound("Branch not found")
        user.branch_id = data.branch_id
    if data.role_ids is not None:
        user.roles = await _roles_for(session, p, data.role_ids)
        changes["roles"] = [r.name for r in user.roles]
    await session.flush()
    await audit(session, p.company_id, p.user.id, "user.update", "user", user.id, changes)
    return user


# ---- roles
async def create_role(session, p: Principal, data) -> Role:
    _check_grantable(p, data.permissions)
    if (await session.execute(select(Role.id).where(Role.company_id == p.company_id, Role.name == data.name))).first():
        raise Conflict("Role name already exists")
    role = await RoleRepo(session, p.company_id).add(
        name=data.name, description=data.description,
        permissions=[RolePermission(permission=x) for x in sorted(set(data.permissions))])
    await audit(session, p.company_id, p.user.id, "role.create", "role", role.id, {"name": role.name})
    return role


async def update_role(session, p: Principal, role_id: str, data) -> Role:
    role = await RoleRepo(session, p.company_id).get(role_id)
    if not role:
        raise NotFound("Role not found")
    if role.name == "Company Admin":
        raise Conflict("The Company Admin role cannot be modified")
    _check_grantable(p, data.permissions)
    role.name, role.description = data.name, data.description
    role.permissions = [RolePermission(permission=x) for x in sorted(set(data.permissions))]
    await session.flush()
    await audit(session, p.company_id, p.user.id, "role.update", "role", role.id, {"permissions": len(role.permissions)})
    return role


async def delete_role(session, p: Principal, role_id: str) -> None:
    repo = RoleRepo(session, p.company_id)
    role = await repo.get(role_id)
    if not role:
        raise NotFound("Role not found")
    if role.is_system:
        raise Conflict("System roles cannot be deleted")
    in_use = (await session.execute(select(func.count()).select_from(User).join(User.roles).where(
        Role.id == role_id))).scalar_one()
    if in_use:
        raise Conflict(f"Role is assigned to {in_use} user(s)")
    await repo.delete(role)
    await audit(session, p.company_id, p.user.id, "role.delete", "role", role_id)


# ---- branches
async def create_branch(session, p: Principal, data) -> Branch:
    plan = await session.get(Plan, p.company.plan_id) if p.company.plan_id else None
    n = (await session.execute(select(func.count()).select_from(Branch).where(Branch.company_id == p.company_id))).scalar_one()
    if plan and n >= plan.max_branches:
        raise Forbidden(f"Plan limit reached: {plan.max_branches} branches")
    if (await session.execute(select(Branch.id).where(Branch.company_id == p.company_id, Branch.code == data.code))).first():
        raise Conflict("Branch code already exists")
    b = await BranchRepo(session, p.company_id).add(code=data.code, name=data.name, address=data.address)
    await audit(session, p.company_id, p.user.id, "branch.create", "branch", b.id, {"code": b.code})
    return b
