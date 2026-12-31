# Requirements Specification & Business Workflows

Functional scope is the module list in the product brief (Dashboard, CRM, Sales, Purchase, Inventory, Finance, HR, Projects, Manufacturing, Assets, Support, Documents, Reporting, AI layer). This file records the non-functional requirements and the workflow state machines that tie modules together.

## Non-functional
| Area | Requirement |
|---|---|
| Isolation | No query returns another tenant's rows; verified by automated cross-tenant tests |
| Security | Argon2/bcrypt hashing, 15-min access JWT, rotating refresh tokens with reuse detection, rate limiting, audit trail |
| Integrity | Transactional workflows, idempotency keys, balanced journals |
| API | `/api/v1`, pagination (`page`,`page_size`), filtering, sorting, OpenAPI |
| Observability | Structured JSON logs, request IDs, Prometheus metrics |

## Workflows (state machines)
```mermaid
stateDiagram-v2
  [*] --> Lead
  Lead --> Opportunity: qualify
  Opportunity --> Quotation: propose
  Quotation --> SalesOrder: accept (approval if > threshold)
  SalesOrder --> Delivery: ship (stock out)
  Delivery --> Invoice: bill (AR + revenue journal)
  Invoice --> Payment: receive (cash journal)
  Payment --> [*]
```
**Lead to Cash** postings: Invoice → Dr AR / Cr Revenue / Cr Tax payable. Payment → Dr Bank / Cr AR. Delivery → Dr COGS / Cr Inventory.

**Procure to Pay**: PR → approval → RFQ → supplier quote → PO → goods receipt (Dr Inventory / Cr GRNI) → vendor bill (Dr GRNI / Dr Tax / Cr AP) → payment (Dr AP / Cr Bank).

**Project to Profit**: Task → Timesheet → cost = hours × resource rate; billable hours → invoice lines; profitability = invoiced − (labour + expenses).

**Hire to Retire**: Requisition → Candidate → Offer → Employee (onboarding checklist) → Attendance/Leave → Payroll run (Dr Salary expense / Cr Payable) → Reviews → Offboarding.

**Manufacturing**: Demand → MRP (BOM explosion vs stock) → PR/MO → work orders → QC → finished goods receipt → delivery.

Every transition: one DB transaction, one audit row, one domain event, idempotency key honoured.

## Approval rules
AI-proposed actions on payments, employees, purchases are stored as `pending` and execute only after a human with the relevant `approve` permission accepts.
