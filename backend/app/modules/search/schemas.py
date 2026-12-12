from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel

from app.modules.catalogue.schemas import Availability, ProductRead
from app.modules.locations.schemas import MerchantLocationRead
from app.modules.merchants.schemas import MerchantRead


class NearbyProductRead(BaseModel):
    listing_id: UUID
    product: ProductRead
    merchant: MerchantRead
    location: MerchantLocationRead
    price_minor: int | None
    currency: str
    availability: Availability
    distance_meters: float | None


class NearbyProductPage(BaseModel):
    items: list[NearbyProductRead]
    total: int
    limit: int
    offset: int


class NearbyStoreRead(BaseModel):
    merchant: MerchantRead
    location: MerchantLocationRead
    distance_meters: float | None


class NearbyStorePage(BaseModel):
    items: list[NearbyStoreRead]
    total: int
    limit: int
    offset: int
