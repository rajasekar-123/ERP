# Known Limitations (Phase 1)
- Not verified on PostgreSQL: all tests run on SQLite. RLS migration (0002) is untested; the compose file uses one DB user, but RLS requires a non-owner runtime role (owner for migrations, `erp_app` at runtime).
- Rate limiting is per-process memory; needs Redis for multi-instance.
- Access/refresh tokens are stored in localStorage (XSS trade-off, see store/auth.ts).
- Email is globally unique, so one person cannot belong to two companies yet.
- `Super Admin` is defined in the permission templates but there is no platform portal yet.
- No Idempotency-Key support yet (needed with the Phase 2 workflows).
- Dashboard shows only user/branch/role counts and audit activity; business KPIs need Phase 2 data.
- No frontend unit/E2E tests yet.
