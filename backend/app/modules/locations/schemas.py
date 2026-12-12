from __future__ import annotations

from decimal import Decimal
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator


class MerchantLocationCreate(BaseModel):
    name: Annotated[
        str, StringConstraints(min_length=1, max_length=255, strip_whitespace=True)
    ]
    address: str | None = None
    city: str | None = Field(default=None, max_length=120)
    town: str | None = Field(default=None, max_length=120)
    state: str | None = Field(default=None, max_length=120)
    region: str | None = Field(default=None, max_length=120)
    country: str | None = Field(default=None, max_length=120)
    latitude: Decimal | None = Field(default=None, ge=-90, le=90)
    longitude: Decimal | None = Field(default=None, ge=-180, le=180)
    contact_email: str | None = Field(default=None, max_length=320)
    contact_phone: str | None = Field(default=None, max_length=40)

    @model_validator(mode="after")
    def coordinates_must_be_paired(self) -> "MerchantLocationCreate":
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("latitude and longitude must be provided together")
        if self.state and self.region and self.state != self.region:
            raise ValueError("state and legacy region fields must match when both are given")
        return self


class MerchantLocationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    address: str | None
    city: str | None
    town: str | None
    state: str | None
    country: str | None
    latitude: Decimal | None
    longitude: Decimal | None
    contact_email: str | None
    contact_phone: str | None
