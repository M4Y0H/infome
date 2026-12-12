from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import get_db
from app.modules.catalogue import repository as catalogue_repository
from app.modules.catalogue.schemas import (
    Availability,
    ProductCreate,
    ProductPage,
    ProductRead,
)
from app.modules.materials import repository as materials_repository
from app.modules.materials.schemas import MaterialEvidenceRead
from app.modules.recommendations import repository as recommendations_repository
from app.modules.recommendations.schemas import (
    ProductRecommendationCreate,
    ProductRecommendationPage,
    ProductRecommendationRead,
)

router = APIRouter(prefix="/api/v1/products", tags=["products"])
DatabaseSession = Annotated[Session, Depends(get_db)]


@router.post("", response_model=ProductRead, status_code=status.HTTP_201_CREATED)
def create_product(data: ProductCreate, session: DatabaseSession) -> ProductRead:
    try:
        return catalogue_repository.create_product(session, data)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(error)
        ) from error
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
    products, total = catalogue_repository.list_products(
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
    product = catalogue_repository.get_product(session, product_id)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    return product


@router.get("/{product_id}/materials", response_model=list[MaterialEvidenceRead])
def get_product_materials(
    product_id: UUID, session: DatabaseSession
) -> list[MaterialEvidenceRead]:
    if catalogue_repository.get_product(session, product_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    return list(materials_repository.get_product_material_evidence(session, product_id))


@router.post(
    "/{product_id}/recommendations",
    response_model=ProductRecommendationRead,
    status_code=status.HTTP_201_CREATED,
)
def create_product_recommendation(
    product_id: UUID,
    data: ProductRecommendationCreate,
    session: DatabaseSession,
) -> ProductRecommendationRead:
    if catalogue_repository.get_product(session, product_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    if data.recommended_product_id == product_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="A product cannot recommend itself.",
        )
    if catalogue_repository.get_product(session, data.recommended_product_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recommended product not found.",
        )
    try:
        return recommendations_repository.create_product_recommendation(
            session, product_id, data
        )
    except IntegrityError as error:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This recommendation already exists.",
        ) from error


@router.get(
    "/{product_id}/recommendations",
    response_model=ProductRecommendationPage,
)
def list_product_recommendations(
    product_id: UUID,
    session: DatabaseSession,
    recommendation_type: str | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ProductRecommendationPage:
    if catalogue_repository.get_product(session, product_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    recommendations, total = recommendations_repository.list_product_recommendations(
        session,
        product_id,
        recommendation_type=recommendation_type,
        limit=limit,
        offset=offset,
    )
    return ProductRecommendationPage(
        items=recommendations, total=total, limit=limit, offset=offset
    )
