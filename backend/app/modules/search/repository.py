from collections.abc import Sequence
from decimal import Decimal

from sqlalchemy import Float, case, func, or_, select
from sqlalchemy.orm import Session, joinedload, selectinload
from sqlalchemy.sql.elements import ColumnElement

from app.modules.catalogue.models import Product, ProductListing
from app.modules.locations.models import MerchantLocation
from app.modules.merchants.models import Merchant


NEARBY_SEARCH_RADIUS_METERS = 15_000


def search_nearby_products(
    session: Session,
    *,
    latitude: Decimal | None,
    longitude: Decimal | None,
    city: str | None,
    country: str | None,
    query: str | None,
    limit: int,
    offset: int,
) -> tuple[Sequence[tuple[ProductListing, float | None]], int]:
    distance = None
    normalized_query = query.strip() if query else None
    if normalized_query == "":
        normalized_query = None
    filters: list[ColumnElement[bool]] = [ProductListing.location_id.is_not(None)]
    if latitude is not None and longitude is not None:
        filters.append(MerchantLocation.location.is_not(None))
        search_point = func.ST_SetSRID(
            func.ST_MakePoint(longitude, latitude), 4326
        ).cast(MerchantLocation.location.type)
        filters.append(
            func.ST_DWithin(
                MerchantLocation.location, search_point, NEARBY_SEARCH_RADIUS_METERS
            )
        )
        distance = func.ST_Distance(
            MerchantLocation.location, search_point
        ).cast(Float)
    elif city is not None:
        normalized_city = city.strip().lower()
        filters.append(
            or_(
                func.lower(MerchantLocation.city) == normalized_city,
                func.lower(MerchantLocation.town) == normalized_city,
            )
        )
        if country is not None:
            filters.append(
                func.lower(MerchantLocation.country) == country.strip().lower()
            )
    else:
        raise ValueError("Provide GPS coordinates or a city/town.")

    if normalized_query:
        search_term = f"%{normalized_query}%"
        filters.append(
            or_(
                Product.name.ilike(search_term),
                Product.description.ilike(search_term),
                Product.brand.ilike(search_term),
            )
        )

    base = (
        select(ProductListing.id)
        .join(Product, ProductListing.product_id == Product.id)
        .join(MerchantLocation, ProductListing.location_id == MerchantLocation.id)
        .where(*filters)
    )
    total = session.scalar(
        select(func.count()).select_from(base.subquery())
    ) or 0
    relevance = (
        case(
            (Product.name.ilike(f"{normalized_query}%"), 3),
            (Product.name.ilike(f"%{normalized_query}%"), 2),
            (Product.description.ilike(f"%{normalized_query}%"), 1),
            (Product.brand.ilike(f"%{normalized_query}%"), 1),
            else_=0,
        )
        if normalized_query
        else 0
    )
    availability_rank = case(
        (ProductListing.availability == "in_stock", 3),
        (ProductListing.availability == "preorder", 2),
        (ProductListing.availability == "unknown", 1),
        else_=0,
    )
    ordering = [relevance.desc()] if normalized_query else []
    ordering.append(availability_rank.desc())
    if distance is not None:
        ordering.append(distance.asc().nullslast())
    statement = (
        select(ProductListing)
        .join(Product, ProductListing.product_id == Product.id)
        .join(Merchant, ProductListing.merchant_id == Merchant.id)
        .join(MerchantLocation, ProductListing.location_id == MerchantLocation.id)
        .where(*filters)
        .options(
            joinedload(ProductListing.product).options(
                selectinload(Product.images),
                selectinload(Product.listings).joinedload(ProductListing.merchant),
            ),
            joinedload(ProductListing.merchant).selectinload(Merchant.locations),
            joinedload(ProductListing.location),
        )
        .order_by(
            *ordering,
            ProductListing.currency,
            ProductListing.price_minor.asc().nullslast(),
            ProductListing.id,
        )
        .limit(limit)
        .offset(offset)
    )
    if distance is None:
        results = [(listing, None) for listing in session.scalars(statement).all()]
    else:
        results = [
            (listing, float(distance_meters))
            for listing, distance_meters in session.execute(
                statement.add_columns(distance)
            ).all()
        ]
    return results, total


def search_nearby_stores(
    session: Session,
    *,
    latitude: Decimal | None,
    longitude: Decimal | None,
    city: str | None,
    country: str | None,
    query: str | None,
    limit: int,
    offset: int,
) -> tuple[Sequence[tuple[MerchantLocation, float | None]], int]:
    distance = None
    filters: list[ColumnElement[bool]] = []
    if latitude is not None and longitude is not None:
        filters.append(MerchantLocation.location.is_not(None))
        search_point = func.ST_SetSRID(
            func.ST_MakePoint(longitude, latitude), 4326
        ).cast(MerchantLocation.location.type)
        filters.append(
            func.ST_DWithin(
                MerchantLocation.location, search_point, NEARBY_SEARCH_RADIUS_METERS
            )
        )
        distance = func.ST_Distance(
            MerchantLocation.location, search_point
        ).cast(Float)
    elif city is not None:
        normalized_city = city.strip().lower()
        filters.append(
            or_(
                func.lower(MerchantLocation.city) == normalized_city,
                func.lower(MerchantLocation.town) == normalized_city,
            )
        )
        if country is not None:
            filters.append(
                func.lower(MerchantLocation.country) == country.strip().lower()
            )
    else:
        raise ValueError("Provide GPS coordinates or a city/town.")

    normalized_query = query.strip() if query else None
    if normalized_query:
        search_term = f"%{normalized_query}%"
        filters.append(
            or_(
                MerchantLocation.name.ilike(search_term),
                Merchant.name.ilike(search_term),
            )
        )
    base = (
        select(MerchantLocation.id)
        .join(Merchant, MerchantLocation.merchant_id == Merchant.id)
        .where(*filters)
    )
    total = session.scalar(
        select(func.count()).select_from(base.subquery())
    ) or 0
    ordering: list[ColumnElement[object]] = []
    if normalized_query:
        ordering.append(
            case(
                (MerchantLocation.name.ilike(f"{normalized_query}%"), 2),
                (Merchant.name.ilike(f"{normalized_query}%"), 1),
                else_=0,
            ).desc()
        )
    if distance is not None:
        ordering.append(distance.asc())
    ordering.extend([MerchantLocation.name, MerchantLocation.id])
    statement = (
        select(MerchantLocation)
        .join(Merchant, MerchantLocation.merchant_id == Merchant.id)
        .where(*filters)
        .options(
            joinedload(MerchantLocation.merchant).selectinload(Merchant.locations)
        )
        .order_by(*ordering)
        .limit(limit)
        .offset(offset)
    )
    if distance is None:
        results = [(location, None) for location in session.scalars(statement).all()]
    else:
        results = [
            (location, float(distance_meters))
            for location, distance_meters in session.execute(
                statement.add_columns(distance)
            ).all()
        ]
    return results, total
