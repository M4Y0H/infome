from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from pydantic import AnyHttpUrl, BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.modules.locations.schemas import MerchantLocationCreate, MerchantLocationRead


class MerchantCreate(BaseModel):
    name: Annotated[
        str, StringConstraints(min_length=1, max_length=255, strip_whitespace=True)
    ]
    website: AnyHttpUrl | None = None
    contact_email: str | None = Field(default=None, max_length=320)
    contact_phone: str | None = Field(default=None, max_length=40)
    locations: list[MerchantLocationCreate] = Field(default_factory=list)
    address: str | None = None
    city: str | None = Field(default=None, max_length=120)
    region: str | None = Field(default=None, max_length=120)
    country: str | None = Field(default=None, max_length=120)
    latitude: Decimal | None = Field(default=None, ge=-90, le=90)
    longitude: Decimal | None = Field(default=None, ge=-180, le=180)

    @model_validator(mode="after")
    def coordinates_must_be_paired(self) -> "MerchantCreate":
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("latitude and longitude must be provided together")
        if self.locations and any(
            value is not None
            for value in (
                self.address,
                self.city,
                self.region,
                self.country,
                self.latitude,
                self.longitude,
            )
        ):
            raise ValueError("Provide either locations or legacy single-location fields.")
        return self


class MerchantRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    website: str | None
    address: str | None
    city: str | None
    region: str | None
    country: str | None
    latitude: Decimal | None
    longitude: Decimal | None
    contact_email: str | None
    contact_phone: str | None
    created_at: datetime
    locations: list[MerchantLocationRead] = Field(default_factory=list)


class MerchantPage(BaseModel):
    items: list[MerchantRead]
    total: int
    limit: int
    offset: int
