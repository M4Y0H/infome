from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_db
from app.modules.search import repository
from app.modules.search.schemas import (
    NearbyProductPage,
    NearbyProductRead,
    NearbyStorePage,
    NearbyStoreRead,
)

router = APIRouter(prefix="/api/v1/discovery", tags=["discovery"])
DatabaseSession = Annotated[Session, Depends(get_db)]


@router.get("/nearby", response_model=NearbyProductPage)
def search_nearby_products(
    session: DatabaseSession,
    latitude: Annotated[Decimal | None, Query(ge=-90, le=90)] = None,
    longitude: Annotated[Decimal | None, Query(ge=-180, le=180)] = None,
    city_or_town: Annotated[str | None, Query(min_length=1, max_length=120)] = None,
    country: Annotated[str | None, Query(min_length=1, max_length=120)] = None,
    query: Annotated[str | None, Query(min_length=1, max_length=255)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> NearbyProductPage:
    has_latitude = latitude is not None
    has_longitude = longitude is not None
    if has_latitude != has_longitude:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="latitude and longitude must be provided together.",
        )
    if has_latitude == (city_or_town is not None):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Provide either GPS coordinates or a city/town.",
        )
    if latitude is not None and session.get_bind().dialect.name != "postgresql":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="GPS nearby search requires the PostGIS database.",
        )

    results, total = repository.search_nearby_products(
        session,
        latitude=latitude,
        longitude=longitude,
        city=city_or_town,
        country=country,
        query=query,
        limit=limit,
        offset=offset,
    )
    items = [
        NearbyProductRead(
            listing_id=listing.id,
            product=listing.product,
            merchant=listing.merchant,
            location=listing.location,
            price_minor=listing.price_minor,
            currency=listing.currency,
            availability=listing.availability,
            distance_meters=distance_meters,
        )
        for listing, distance_meters in results
        if listing.location is not None
    ]
    return NearbyProductPage(items=items, total=total, limit=limit, offset=offset)


@router.get("/nearby/stores", response_model=NearbyStorePage)
def search_nearby_stores(
    session: DatabaseSession,
    latitude: Annotated[Decimal | None, Query(ge=-90, le=90)] = None,
    longitude: Annotated[Decimal | None, Query(ge=-180, le=180)] = None,
    city_or_town: Annotated[str | None, Query(min_length=1, max_length=120)] = None,
    country: Annotated[str | None, Query(min_length=1, max_length=120)] = None,
    query: Annotated[str | None, Query(min_length=1, max_length=255)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> NearbyStorePage:
    has_latitude = latitude is not None
    has_longitude = longitude is not None
    if has_latitude != has_longitude:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="latitude and longitude must be provided together.",
        )
    if has_latitude == (city_or_town is not None):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Provide either GPS coordinates or a city/town.",
        )
    if latitude is not None and session.get_bind().dialect.name != "postgresql":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="GPS nearby search requires the PostGIS database.",
        )
    results, total = repository.search_nearby_stores(
        session,
        latitude=latitude,
        longitude=longitude,
        city=city_or_town,
        country=country,
        query=query,
        limit=limit,
        offset=offset,
    )
    items = [
        NearbyStoreRead(
            merchant=location.merchant,
            location=location,
            distance_meters=distance_meters,
        )
        for location, distance_meters in results
    ]
    return NearbyStorePage(items=items, total=total, limit=limit, offset=offset)
