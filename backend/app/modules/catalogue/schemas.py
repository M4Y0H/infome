from __future__ import annotations

from datetime import datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import AnyHttpUrl, BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.modules.merchants.schemas import MerchantRead


Availability = Literal["in_stock", "out_of_stock", "preorder", "unknown"]


class ProductCategoryCreate(BaseModel):
    name: Annotated[
        str, StringConstraints(min_length=1, max_length=120, strip_whitespace=True)
    ]
    parent_id: UUID | None = None
    attributes_schema: dict[str, Any] = Field(default_factory=dict)


class ProductCategoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    parent_id: UUID | None
    attributes_schema: dict[str, Any]
    created_at: datetime


class ProductCategoryPage(BaseModel):
    items: list[ProductCategoryRead]
    total: int
    limit: int
    offset: int


class ProductImageCreate(BaseModel):
    image_url: AnyHttpUrl
    alt_text: str | None = Field(default=None, max_length=255)
    position: int = Field(default=0, ge=0)


class ProductCreate(BaseModel):
    name: Annotated[
        str, StringConstraints(min_length=1, max_length=255, strip_whitespace=True)
    ]
    description: str | None = None
    category: str | None = Field(default=None, max_length=100)
    category_id: UUID | None = None
    attributes: dict[str, Any] = Field(default_factory=dict)
    brand: str | None = Field(default=None, max_length=160)
    images: list[ProductImageCreate] = Field(default_factory=list)


class ProductImageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    image_url: str
    alt_text: str | None
    position: int


class ProductListingCreate(BaseModel):
    merchant_id: UUID
    location_id: UUID | None = None
    product_url: AnyHttpUrl
    price_minor: int | None = Field(default=None, ge=0)
    currency: str = Field(default="NGN", pattern=r"^[A-Z]{3}$")
    availability: Availability = "unknown"


class ProductListingUpdate(BaseModel):
    product_url: AnyHttpUrl | None = None
    price_minor: int | None = Field(default=None, ge=0)
    currency: str | None = Field(default=None, pattern=r"^[A-Z]{3}$")
    availability: Availability | None = None

    @model_validator(mode="after")
    def require_changes(self) -> "ProductListingUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one listing field must be provided")
        for field in ("product_url", "currency", "availability"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self


class ProductListingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    product_id: UUID
    merchant_id: UUID
    location_id: UUID | None
    product_url: str
    price_minor: int | None
    currency: str
    availability: Availability
    created_at: datetime
    updated_at: datetime
    merchant: MerchantRead


class ProductRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    description: str | None
    category: str | None
    category_id: UUID | None
    attributes: dict[str, Any]
    brand: str | None
    created_at: datetime
    images: list[ProductImageRead]
    listings: list[ProductListingRead]


class ProductPage(BaseModel):
    items: list[ProductRead]
    total: int
    limit: int
    offset: int


class ProductListingPage(BaseModel):
    items: list[ProductListingRead]
    total: int
    limit: int
    offset: int
