from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.catalog import repository
from app.catalog.schemas import (
    Availability,
    MaterialEvidenceRead,
    ProductCreate,
    ProductPage,
    ProductRead,
)
from app.db.session import get_db

router = APIRouter(prefix="/api/v1/products", tags=["products"])
DatabaseSession = Annotated[Session, Depends(get_db)]


@router.post("", response_model=ProductRead, status_code=status.HTTP_201_CREATED)
def create_product(data: ProductCreate, session: DatabaseSession) -> ProductRead:
    try:
        return repository.create_product(session, data)
    except IntegrityError as error:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Product conflicts with an existing catalogue record.",
        ) from error


@router.get("", response_model=ProductPage)
def list_products(
    session: DatabaseSession,
    name: str | None = None,
    category: str | None = None,
    brand: str | None = None,
    merchant_id: UUID | None = None,
    availability: Availability | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ProductPage:
    products, total = repository.list_products(
        session,
        name=name,
        category=category,
        brand=brand,
        merchant_id=merchant_id,
        availability=availability,
        limit=limit,
        offset=offset,
    )
    return ProductPage(items=products, total=total, limit=limit, offset=offset)


@router.get("/{product_id}", response_model=ProductRead)
def get_product(product_id: UUID, session: DatabaseSession) -> ProductRead:
    product = repository.get_product(session, product_id)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    return product


@router.get("/{product_id}/materials", response_model=list[MaterialEvidenceRead])
def get_product_materials(
    product_id: UUID, session: DatabaseSession
) -> list[MaterialEvidenceRead]:
    if repository.get_product(session, product_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    return list(repository.get_product_material_evidence(session, product_id))
