from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    AnyHttpUrl,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)


Availability = Literal["in_stock", "out_of_stock", "preorder", "unknown"]
EvidenceType = Literal[
    "manufacturer_label",
    "retailer_description",
    "manual_verification",
    "ai_guess",
    "legacy_claim",
    "other",
]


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
    brand: str | None = Field(default=None, max_length=160)
    images: list[ProductImageCreate] = Field(default_factory=list)


class ProductImageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    image_url: str
    alt_text: str | None
    position: int


class MerchantCreate(BaseModel):
    name: Annotated[
        str, StringConstraints(min_length=1, max_length=255, strip_whitespace=True)
    ]
    website: AnyHttpUrl | None = None
    address: str | None = None
    city: str | None = Field(default=None, max_length=120)
    region: str | None = Field(default=None, max_length=120)
    country: str | None = Field(default=None, max_length=120)
    latitude: Decimal | None = Field(default=None, ge=-90, le=90)
    longitude: Decimal | None = Field(default=None, ge=-180, le=180)
    contact_email: str | None = Field(default=None, max_length=320)
    contact_phone: str | None = Field(default=None, max_length=40)

    @model_validator(mode="after")
    def coordinates_must_be_paired(self) -> "MerchantCreate":
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("latitude and longitude must be provided together")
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


class ProductListingCreate(BaseModel):
    merchant_id: UUID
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
    brand: str | None
    created_at: datetime
    images: list[ProductImageRead]
    listings: list[ProductListingRead]


class ProductPage(BaseModel):
    items: list[ProductRead]
    total: int
    limit: int
    offset: int


class MerchantPage(BaseModel):
    items: list[MerchantRead]
    total: int
    limit: int
    offset: int


class ProductListingPage(BaseModel):
    items: list[ProductListingRead]
    total: int
    limit: int
    offset: int


class MaterialRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    created_at: datetime


class MaterialPage(BaseModel):
    items: list[MaterialRead]
    total: int
    limit: int
    offset: int


class MaterialEvidenceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    product_id: UUID
    material_id: UUID
    material_name: str
    percentage: Decimal | None
    source_url: str
    raw_evidence: str | None
    evidence_type: EvidenceType
    confidence: Decimal | None
    verification_status: str
    retrieved_at: datetime
