"""Row-level security on tenant tables (PostgreSQL only).

Second isolation barrier behind TenantRepository. Policies match rows whose company_id equals the
per-transaction setting app.company_id, which the API sets after authenticating each request.
NOTE: the app DB role must NOT be the table owner / superuser, or RLS is bypassed. NOT yet verified
against a live PostgreSQL instance in this repository's CI (no PG available in the dev environment).
"""
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

# `users` is deliberately excluded: login resolves a user by email before any tenant is known.
# Users are protected by TenantRepository + token/tenant claim checks.
TABLES = ["branches", "roles", "audit_logs"]


def upgrade() -> None:
    if op.get_bind().dialect.name != "postgresql":
        return
    for t in TABLES:
        op.execute(f"ALTER TABLE {t} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {t} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY tenant_isolation ON {t} "
            f"USING (company_id = current_setting('app.company_id', true))"
        )


def downgrade() -> None:
    if op.get_bind().dialect.name != "postgresql":
        return
    for t in TABLES:
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation ON {t}")
        op.execute(f"ALTER TABLE {t} DISABLE ROW LEVEL SECURITY")
