# Architecture & Implementation Plan

## 1. Principles
- **Modular monolith.** One FastAPI deployable; each business domain is a package with its own models, schemas, repositories, services and routers. Modules talk through service interfaces and domain events, never by importing each other's repositories. A module can be extracted to a service later because events already cross the boundary.
- **Tenant isolation in depth.** (1) Every tenant-owned table has a non-null `company_id`. (2) Repositories derive from `TenantRepository`, which injects `company_id` into every query and insert; there is no code path to read tenant data without it. (3) On PostgreSQL, Row-Level Security policies keyed on `SET LOCAL app.company_id` are a second barrier (migration-applied; see Known Limitations until verified on a live PG).
- **Financial integrity.** Journal entries are append-only, must balance (debits == credits, checked in the service and by a DB check at posting), and are tied to a financial period. Money is `Numeric(18,2)`, never float.
- **Idempotency + audit.** State-changing workflow endpoints accept `Idempotency-Key`; every mutation writes an `audit_logs` row in the same transaction.
- **AI is read-through-RBAC.** The AI layer calls the same service layer as the UI under the caller's identity, so it can only see what the user can see. Write actions are proposals stored in `ai_actions` and need explicit human approval.

## 2. System diagram
```mermaid
flowchart LR
  subgraph Client
    SPA[React + TS SPA]
  end
  SPA -->|REST /api/v1, WS| NGINX[Nginx]
  NGINX --> API[FastAPI modular monolith]
  subgraph API
    CORE[Core: auth, tenants, RBAC, audit, events]
    BIZ[Business modules: CRM, Sales, Purchase, Inventory, Finance, HR, Projects, Mfg, Assets, Support, Docs, Reports]
    AI[AI layer: engines, agents, RAG]
  end
  API --> PG[(PostgreSQL)]
  API --> REDIS[(Redis: cache, rate limit, pub/sub)]
  API --> KAFKA[[Kafka: domain events]]
  KAFKA --> WORKER[Celery workers]
  WORKER --> PG
  AI --> QDRANT[(Qdrant)]
  AI --> NEO4J[(Neo4j)]
  API --> S3[(S3-compatible storage)]
  PROM[Prometheus] --> API
  GRAF[Grafana] --> PROM
```

## 3. Backend layout
```
backend/app/
  core/        config, security (argon2/bcrypt, JWT), logging, exceptions, deps
  db/          base, session, tenant-aware repository base
  models/      SQLAlchemy 2.0 models (per module as they land)
  schemas/     Pydantic v2 DTOs
  repositories/ data access (tenant-scoped)
  services/    business logic, transactions, audit, events
  api/v1/      routers (thin: validate, authorise, delegate)
  ai/          (Phase 5) engines, tools, RAG, graph
```
Layers: router → service → repository → model. Services receive repositories through FastAPI `Depends`.

## 4. Phased plan & status
Status legend: ☐ not started · ◐ in progress · ☑ done **and tested**. See `05-implementation-checklist.md` for the live list.

| Phase | Scope |
|---|---|
| 1 Foundation | Architecture docs, DB, auth (JWT + rotation), tenants, RBAC, audit, dashboard, frontend shell |
| 2 Core business | CRM, Sales, Purchase, Inventory, Accounting (+ Lead-to-Cash, Procure-to-Pay) |
| 3 Operations | HRM/payroll, Projects, Manufacturing, Assets, Support |
| 4 Automation | Approval workflows, notifications, reports, documents, Kafka events |
| 5 AI | RAG, KG, memory, forecasting, proactive intelligence, agents |
| 6 Hardening | Security, performance, E2E, deploy, docs |

Realistically this is many months of engineering. Each phase is delivered as tested vertical slices; nothing is marked done until tests pass.
