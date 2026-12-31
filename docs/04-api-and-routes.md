# API Specification & Frontend Routes

Live OpenAPI: `/api/v1/docs` (Swagger) and `/api/v1/openapi.json`.

## Phase 1 endpoints (implemented)
| Method | Path | Purpose | Permission |
|---|---|---|---|
| POST | /api/v1/auth/register-company | Create tenant + admin | public (rate-limited) |
| POST | /api/v1/auth/login | Email/password → token pair | public |
| POST | /api/v1/auth/refresh | Rotate refresh token | refresh token |
| POST | /api/v1/auth/logout | Revoke refresh token family | auth |
| GET | /api/v1/auth/me | Current user, roles, permissions | auth |
| GET/POST | /api/v1/users | List / create users | users:view / users:create |
| PATCH | /api/v1/users/{id} | Update, activate, assign roles | users:edit |
| GET/POST | /api/v1/roles | List / create custom roles | roles:view / roles:create |
| PUT | /api/v1/roles/{id} | Edit role permissions | roles:edit |
| GET | /api/v1/permissions | Permission catalogue | roles:view |
| GET/POST | /api/v1/branches | Branches | company:view / company:edit |
| GET/PATCH | /api/v1/company | Tenant settings, branding, modules | company:view / company:edit |
| GET | /api/v1/audit-logs | Paged audit trail | audit:view |
| GET | /api/v1/dashboard/summary | KPI summary | dashboard:view |
| GET | /health | Liveness | public |

Conventions: list endpoints return `{items,total,page,page_size}`; errors return `{error:{code,message,details}}`.

## Frontend routes
`/login`, `/register`, `/` (dashboard), `/crm/*`, `/sales/*`, `/purchase/*`, `/inventory/*`, `/finance/*`, `/hr/*`, `/projects/*`, `/manufacturing/*`, `/assets/*`, `/support/*`, `/documents`, `/reports`, `/ai`, `/settings/{company,users,roles,branches,audit}`.
Phase 1 ships: `/login`, `/register`, `/`, `/settings/users`, `/settings/roles`, `/settings/audit`. Routes for unbuilt modules are **not** registered (no placeholder pages); the sidebar shows only built modules.
