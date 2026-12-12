from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_db
from app.modules.locations import repository as locations_repository
from app.modules.locations.schemas import (
    MerchantLocationCreate,
    MerchantLocationRead,
)
from app.modules.merchants import repository
from app.modules.merchants.schemas import (
    MerchantCreate,
    MerchantPage,
    MerchantRead,
)

router = APIRouter(prefix="/api/v1/merchants", tags=["merchants"])
DatabaseSession = Annotated[Session, Depends(get_db)]


@router.post("", response_model=MerchantRead, status_code=status.HTTP_201_CREATED)
def create_merchant(data: MerchantCreate, session: DatabaseSession) -> MerchantRead:
    return repository.create_merchant(session, data)


@router.get("", response_model=MerchantPage)
def list_merchants(
    session: DatabaseSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> MerchantPage:
    merchants, total = repository.list_merchants(session, limit=limit, offset=offset)
    return MerchantPage(items=merchants, total=total, limit=limit, offset=offset)


@router.get("/{merchant_id}", response_model=MerchantRead)
def get_merchant(merchant_id: UUID, session: DatabaseSession) -> MerchantRead:
    merchant = repository.get_merchant(session, merchant_id)
    if merchant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Merchant not found.")
    return merchant


@router.post(
    "/{merchant_id}/locations",
    response_model=MerchantLocationRead,
    status_code=status.HTTP_201_CREATED,
)
def create_merchant_location(
    merchant_id: UUID,
    data: MerchantLocationCreate,
    session: DatabaseSession,
) -> MerchantLocationRead:
    merchant = repository.get_merchant(session, merchant_id)
    if merchant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Merchant not found.")
    return locations_repository.add_merchant_location(session, merchant, data)
