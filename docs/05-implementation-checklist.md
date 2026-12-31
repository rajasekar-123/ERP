# Implementation Checklist & Status

☑ done and tested · ◐ partial · ☐ not started

## Phase 0 - Planning
- ☑ Architecture, requirements/workflows, ER diagram, API/routes (docs/01-04)

## Phase 1 - Foundation
- ☑ Company registration, tenant creation, default roles seeded (20 backend tests)
- ☑ Auth: argon2 hashing, 15-min JWT, refresh rotation with reuse detection, logout, rate limiting
- ☑ RBAC: 6 actions x 19 resources, custom roles, no privilege escalation, system-role protections
- ☑ Users CRUD (create/list/search/paginate/activate), plan user limit
- ☑ Branches, company settings, plan-limited modules
- ☑ Audit log (same transaction as change), tenant-scoped
- ☑ Tenant isolation at application layer (TenantRepository) with cross-tenant tests
- ☑ Dashboard summary (real data only)
- ☑ Frontend: login, register, collapsible sidebar, breadcrumbs, dark/light, users table, roles matrix, audit log, skeleton/empty/error states, confirm dialogs, toasts. Verified manually in Chrome: register -> dashboard -> roles page, no console errors
- ◐ Alembic: initial migration generated and applied on SQLite; Postgres RLS migration written, **not run on PostgreSQL**
- ◐ Docker: Dockerfile/compose written, **not built or run** (Docker unavailable here)
- ☐ Branch/company switcher, notification centre, global search, AI panel (UI shells deferred until backing features exist)
- ☐ Super admin portal, subscription management UI, custom fields, multi-company per user
- ☐ Frontend tests, Playwright E2E, CI pipeline, Redis-backed rate limiting, Celery, Prometheus

## Phases 2-6: not started
CRM, Sales, Purchase, Inventory, Accounting, HRM, Projects, Manufacturing, Assets, Support, Documents, Reports, approvals, Kafka events, all AI engines (RAG, Qdrant, Neo4j, agents), hardening.
