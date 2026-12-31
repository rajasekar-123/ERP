from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import Principal, get_principal
from app.core.ratelimit import auth_rate_limit
from app.db.session import get_session
from app.schemas.core import Login, Me, RefreshIn, RegisterCompany, TokenPair, UserOut
from app.services import auth as svc

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register-company", response_model=TokenPair, status_code=201, dependencies=[Depends(auth_rate_limit)])
async def register_company(data: RegisterCompany, s: AsyncSession = Depends(get_session)):
    await svc.register_company(s, data)
    return await svc.login(s, data.email, data.password)


@router.post("/login", response_model=TokenPair, dependencies=[Depends(auth_rate_limit)])
async def login(data: Login, s: AsyncSession = Depends(get_session)):
    return await svc.login(s, data.email, data.password)


@router.post("/refresh", response_model=TokenPair, dependencies=[Depends(auth_rate_limit)])
async def refresh(data: RefreshIn, s: AsyncSession = Depends(get_session)):
    return await svc.refresh(s, data.refresh_token)


@router.post("/logout", status_code=204)
async def logout(data: RefreshIn, s: AsyncSession = Depends(get_session)):
    await svc.logout(s, data.refresh_token)


@router.get("/me", response_model=Me)
async def me(p: Principal = Depends(get_principal)):
    return Me(user=UserOut.model_validate(p.user), company_id=p.company_id, company_name=p.company.name,
              permissions=sorted(p.permissions), enabled_modules=p.company.enabled_modules)
