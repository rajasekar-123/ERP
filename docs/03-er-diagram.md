# Database ER Diagram

Core (Phase 1, implemented) plus the principal business entities (later phases). Every tenant-owned table carries `company_id`.

```mermaid
erDiagram
  COMPANY ||--o{ BRANCH : has
  COMPANY ||--o{ USER : employs
  COMPANY ||--o{ ROLE : defines
  COMPANY ||--o{ AUDIT_LOG : records
  COMPANY }o--|| SUBSCRIPTION_PLAN : on
  USER }o--o{ ROLE : "user_roles"
  ROLE ||--o{ ROLE_PERMISSION : grants
  USER ||--o{ REFRESH_TOKEN : owns
  COMPANY ||--o{ ACCOUNT : "chart of accounts"
  COMPANY ||--o{ FINANCIAL_PERIOD : has
  JOURNAL_ENTRY ||--|{ JOURNAL_LINE : contains
  JOURNAL_LINE }o--|| ACCOUNT : posts_to
  COMPANY ||--o{ CUSTOMER : has
  CUSTOMER ||--o{ SALES_ORDER : places
  SALES_ORDER ||--|{ SALES_ORDER_LINE : contains
  SALES_ORDER ||--o{ INVOICE : billed_by
  INVOICE ||--o{ PAYMENT : settled_by
  INVOICE ||--o| JOURNAL_ENTRY : posts
  COMPANY ||--o{ SUPPLIER : has
  SUPPLIER ||--o{ PURCHASE_ORDER : receives
  PURCHASE_ORDER ||--o{ GOODS_RECEIPT : fulfilled_by
  PRODUCT ||--o{ STOCK_MOVEMENT : moves
  WAREHOUSE ||--o{ STOCK_MOVEMENT : at
  EMPLOYEE ||--o{ TIMESHEET : logs
  PROJECT ||--o{ TASK : has
  TASK ||--o{ TIMESHEET : charged_to
```

Phase 1 tables: `plans`, `companies`, `branches`, `users`, `roles`, `role_permissions`, `user_roles`, `refresh_tokens`, `audit_logs`.
Later phases add tables module-by-module with Alembic revisions.
