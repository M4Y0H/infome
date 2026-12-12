from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import get_db
from app.modules.catalogue import repository
from app.modules.catalogue.models import ProductCategory
from app.modules.catalogue.schemas import (
    ProductCategoryCreate,
    ProductCategoryPage,
    ProductCategoryRead,
)

router = APIRouter(prefix="/api/v1/categories", tags=["product categories"])
DatabaseSession = Annotated[Session, Depends(get_db)]


@router.post("", response_model=ProductCategoryRead, status_code=status.HTTP_201_CREATED)
def create_category(
    data: ProductCategoryCreate, session: DatabaseSession
) -> ProductCategoryRead:
    if data.parent_id is not None and session.get(ProductCategory, data.parent_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Parent category not found."
        )
    try:
        return repository.create_product_category(session, data)
    except IntegrityError as error:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A category with this name already exists under that parent.",
        ) from error


@router.get("", response_model=ProductCategoryPage)
def list_categories(
    session: DatabaseSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ProductCategoryPage:
    categories, total = repository.list_product_categories(
        session, limit=limit, offset=offset
    )
    return ProductCategoryPage(items=categories, total=total, limit=limit, offset=offset)
