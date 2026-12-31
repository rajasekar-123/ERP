"""Permission catalogue and default role templates.

A permission is "<resource>:<action>". Roles are per-tenant rows seeded from these
templates at company registration, and are freely editable (custom roles supported).
"""

ACTIONS = ["view", "create", "edit", "delete", "approve", "export"]

RESOURCES = [
    "dashboard", "users", "roles", "company", "audit",
    "crm", "sales", "purchase", "inventory", "finance", "hr", "payroll",
    "projects", "manufacturing", "assets", "support", "documents", "reports", "ai",
]

ALL_PERMISSIONS = [f"{r}:{a}" for r in RESOURCES for a in ACTIONS]


def _p(resources: list[str], actions: list[str]) -> list[str]:
    return [f"{r}:{a}" for r in resources for a in actions]


RW = ["view", "create", "edit"]
RWD = ["view", "create", "edit", "delete"]
FULL = ACTIONS
VIEW = ["view"]

# name -> permissions. "Customer" and "Supplier" are portal roles with minimal access.
DEFAULT_ROLES: dict[str, list[str]] = {
    "Super Admin": ALL_PERMISSIONS,
    "Company Admin": ALL_PERMISSIONS,
    "CEO": _p(RESOURCES, ["view", "export", "approve"]),
    "Sales Manager": _p(["dashboard", "crm", "sales"], FULL) + _p(["inventory", "reports"], VIEW),
    "Sales Executive": _p(["crm", "sales"], RW) + _p(["dashboard", "inventory"], VIEW),
    "Finance Manager": _p(["finance", "reports"], FULL) + _p(["dashboard", "sales", "purchase", "audit"], VIEW),
    "Accountant": _p(["finance"], RWD) + _p(["dashboard", "sales", "purchase"], VIEW),
    "HR Manager": _p(["hr", "payroll"], FULL) + _p(["dashboard", "users"], VIEW),
    "Employee": _p(["dashboard", "hr", "projects", "support"], VIEW),
    "Purchase Manager": _p(["purchase"], FULL) + _p(["dashboard", "inventory"], VIEW),
    "Warehouse Manager": _p(["inventory"], FULL) + _p(["dashboard", "purchase", "sales"], VIEW),
    "Project Manager": _p(["projects"], FULL) + _p(["dashboard", "hr"], VIEW),
    "Manufacturing Manager": _p(["manufacturing"], FULL) + _p(["dashboard", "inventory"], VIEW),
    "Support Executive": _p(["support"], RW) + _p(["dashboard"], VIEW),
    "Customer": ["support:view", "support:create", "sales:view"],
    "Supplier": ["purchase:view"],
}
