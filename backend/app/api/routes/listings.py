from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import get_db
from app.modules.catalogue import repository as catalogue_repository
from app.modules.catalogue.schemas import (
    ProductListingCreate,
    ProductListingPage,
    ProductListingRead,
    ProductListingUpdate,
)
from app.modules.locations import repository as locations_repository
from app.modules.merchants import repository as merchants_repository

router = APIRouter(tags=["product listings"])
DatabaseSession = Annotated[Session, Depends(get_db)]


@router.post(
    "/api/v1/products/{product_id}/listings",
    response_model=ProductListingRead,
    status_code=status.HTTP_201_CREATED,
)
def create_product_listing(
    product_id: UUID, data: ProductListingCreate, session: DatabaseSession
) -> ProductListingRead:
    if catalogue_repository.get_product(session, product_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    if merchants_repository.get_merchant(session, data.merchant_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Merchant not found.")
    if data.location_id is not None:
        location = locations_repository.get_merchant_location(session, data.location_id)
        if location is None or location.merchant_id != data.merchant_id:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="The selected location must belong to the listing merchant.",
            )
    try:
        return catalogue_repository.create_product_listing(session, product_id, data)
    except IntegrityError as error:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This merchant already has a listing at that product URL.",
        ) from error


@router.get(
    "/api/v1/products/{product_id}/listings", response_model=ProductListingPage
)
def list_product_listings(
    product_id: UUID,
    session: DatabaseSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ProductListingPage:
    if catalogue_repository.get_product(session, product_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    listings, total = catalogue_repository.list_product_listings(
        session, product_id, limit=limit, offset=offset
    )
    return ProductListingPage(items=listings, total=total, limit=limit, offset=offset)


@router.get("/api/v1/listings/{listing_id}", response_model=ProductListingRead)
def get_product_listing(listing_id: UUID, session: DatabaseSession) -> ProductListingRead:
    listing = catalogue_repository.get_product_listing(session, listing_id)
    if listing is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Listing not found.")
    return listing


@router.patch("/api/v1/listings/{listing_id}", response_model=ProductListingRead)
def update_product_listing(
    listing_id: UUID,
    data: ProductListingUpdate,
    session: DatabaseSession,
) -> ProductListingRead:
    listing = catalogue_repository.get_product_listing(session, listing_id)
    if listing is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Listing not found.")
    try:
        return catalogue_repository.update_product_listing(session, listing, data)
    except IntegrityError as error:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This merchant already has a listing at that product URL.",
        ) from error


@router.delete("/api/v1/listings/{listing_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product_listing(listing_id: UUID, session: DatabaseSession) -> Response:
    listing = catalogue_repository.get_product_listing(session, listing_id)
    if listing is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Listing not found.")
    catalogue_repository.delete_product_listing(session, listing)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
