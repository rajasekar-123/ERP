from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


def _strong(p: str) -> str:
    if len(p) < 10 or p.lower() == p or p.upper() == p or not any(c.isdigit() for c in p):
        raise ValueError("Password must be 10+ chars with upper, lower case and a digit")
    return p


class RegisterCompany(BaseModel):
    company_name: str = Field(min_length=2, max_length=200)
    admin_name: str = Field(min_length=2, max_length=200)
    email: EmailStr
    password: str
    base_currency: str = Field(default="USD", min_length=3, max_length=3)

    _pw = field_validator("password")(_strong)


class Login(BaseModel):
    email: EmailStr
    password: str


class RefreshIn(BaseModel):
    refresh_token: str


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RoleOut(ORM):
    id: str
    name: str
    description: str | None
    is_system: bool
    permissions: list[str]

    @field_validator("permissions", mode="before")
    @classmethod
    def _flat(cls, v):
        return sorted(getattr(p, "permission", p) for p in v)


class RoleIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    description: str | None = None
    permissions: list[str]


class UserOut(ORM):
    id: str
    email: str
    full_name: str
    is_active: bool
    branch_id: str | None
    roles: list[RoleOut]


class Me(BaseModel):
    user: UserOut
    company_id: str
    company_name: str
    permissions: list[str]
    enabled_modules: list[str]


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=200)
    password: str
    role_ids: list[str] = []
    branch_id: str | None = None

    _pw = field_validator("password")(_strong)


class UserUpdate(BaseModel):
    full_name: str | None = None
    is_active: bool | None = None
    role_ids: list[str] | None = None
    branch_id: str | None = None


class BranchIn(BaseModel):
    code: str = Field(min_length=1, max_length=20)
    name: str = Field(min_length=2, max_length=200)
    address: str | None = None


class BranchOut(ORM, BranchIn):
    id: str
    is_active: bool


class CompanyOut(ORM):
    id: str
    name: str
    slug: str
    base_currency: str
    currencies: list[str]
    enabled_modules: list[str]
    branding: dict
    settings: dict


class CompanyUpdate(BaseModel):
    name: str | None = None
    base_currency: str | None = Field(default=None, min_length=3, max_length=3)
    currencies: list[str] | None = None
    enabled_modules: list[str] | None = None
    branding: dict | None = None
    settings: dict | None = None


class AuditOut(ORM):
    id: str
    user_id: str | None
    action: str
    entity: str
    entity_id: str | None
    changes: dict
    created_at: datetime
