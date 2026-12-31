from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AuditLog


async def audit(session: AsyncSession, company_id: str, user_id: str | None, action: str,
                entity: str, entity_id: str | None = None, changes: dict | None = None) -> None:
    """Written in the caller's transaction so audit and business change commit or fail together.
    Never put secrets (passwords, tokens) in `changes`."""
    session.add(AuditLog(company_id=company_id, user_id=user_id, action=action,
                         entity=entity, entity_id=entity_id, changes=changes or {}))
    await session.flush()
