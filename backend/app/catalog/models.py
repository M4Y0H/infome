from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from app.db.session import Base


class Product(Base):
    __tablename__ = "products"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    category: Mapped[str | None] = mapped_column(String(100))
    brand: Mapped[str | None] = mapped_column(String(160))
    # Kept for compatibility with the initial schema; merchant prices belong on listings.
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="NGN")
    price_minor: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    images: Mapped[list[ProductImage]] = relationship(
        back_populates="product",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by=lambda: (ProductImage.position, ProductImage.id),
    )
    listings: Mapped[list[ProductListing]] = relationship(
        back_populates="product",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by=lambda: (ProductListing.created_at.desc(), ProductListing.id),
    )
    material_evidence: Mapped[list[MaterialEvidence]] = relationship(
        back_populates="product", cascade="all, delete-orphan", passive_deletes=True
    )


class ProductImage(Base):
    __tablename__ = "product_images"
    __table_args__ = (
        UniqueConstraint("product_id", "image_url", name="uq_product_images_product_url"),
        CheckConstraint("position >= 0", name="ck_product_images_position_nonnegative"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    product_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("products.id", ondelete="CASCADE"), nullable=False
    )
    image_url: Mapped[str] = mapped_column(Text, nullable=False)
    alt_text: Mapped[str | None] = mapped_column(String(255))
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    product: Mapped[Product] = relationship(back_populates="images")


class Merchant(Base):
    __tablename__ = "merchants"
    __table_args__ = (
        CheckConstraint(
            "(latitude IS NULL AND longitude IS NULL) OR "
            "(latitude BETWEEN -90 AND 90 AND longitude BETWEEN -180 AND 180)",
            name="ck_merchants_coordinates_valid",
        ),
        Index("ix_merchants_country_region_city", "country", "region", "city"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    website: Mapped[str | None] = mapped_column(Text)
    address: Mapped[str | None] = mapped_column(Text)
    city: Mapped[str | None] = mapped_column(String(120))
    region: Mapped[str | None] = mapped_column(String(120))
    country: Mapped[str | None] = mapped_column(String(120))
    latitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    longitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    contact_email: Mapped[str | None] = mapped_column(String(320))
    contact_phone: Mapped[str | None] = mapped_column(String(40))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    listings: Mapped[list[ProductListing]] = relationship(back_populates="merchant")


class ProductListing(Base):
    __tablename__ = "product_listings"
    __table_args__ = (
        UniqueConstraint("merchant_id", "product_url", name="uq_product_listings_merchant_url"),
        CheckConstraint("price_minor IS NULL OR price_minor >= 0", name="ck_product_listings_price_nonnegative"),
        CheckConstraint("length(currency) = 3", name="ck_product_listings_currency_length"),
        CheckConstraint(
            "availability IN ('in_stock', 'out_of_stock', 'preorder', 'unknown')",
            name="ck_product_listings_availability",
        ),
        Index("ix_product_listings_product_availability", "product_id", "availability"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    product_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("products.id", ondelete="CASCADE"), nullable=False
    )
    merchant_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("merchants.id", ondelete="CASCADE"), nullable=False
    )
    price_minor: Mapped[int | None] = mapped_column(Integer)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="NGN")
    availability: Mapped[str] = mapped_column(String(20), nullable=False, default="unknown")
    product_url: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    product: Mapped[Product] = relationship(back_populates="listings")
    merchant: Mapped[Merchant] = relationship(back_populates="listings")


class Material(Base):
    __tablename__ = "materials"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    evidence: Mapped[list[MaterialEvidence]] = relationship(back_populates="material")

    @validates("name")
    def strip_name(self, key: str, value: str) -> str:
        normalized_name = value.strip()
        if not normalized_name:
            raise ValueError("Material name must not be empty")
        return normalized_name


Index(
    "uq_materials_normalized_name",
    func.lower(Material.name),
    unique=True,
)


class MaterialEvidence(Base):
    """Evidence records stored in the original material_claims table."""

    __tablename__ = "material_claims"
    __table_args__ = (
        CheckConstraint(
            "percentage IS NULL OR (percentage >= 0 AND percentage <= 100)",
            name="ck_material_claims_percentage_range",
        ),
        CheckConstraint(
            "confidence IS NULL OR (confidence >= 0 AND confidence <= 1)",
            name="ck_material_claims_confidence_range",
        ),
        CheckConstraint(
            "evidence_type IN "
            "('manufacturer_label', 'retailer_description', 'manual_verification', "
            "'ai_guess', 'legacy_claim', 'other')",
            name="ck_material_claims_evidence_type",
        ),
        CheckConstraint(
            "NOT (evidence_type = 'ai_guess' AND verification_status = 'verified')",
            name="ck_material_claims_ai_guess_unverified",
        ),
        Index("ix_material_claims_product_id", "product_id"),
        Index("ix_material_claims_material_id", "material_id"),
        Index("ix_material_claims_retrieved_at", "retrieved_at"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    product_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("products.id", ondelete="CASCADE"), nullable=False
    )
    material_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("materials.id", ondelete="RESTRICT"), nullable=False
    )
    # Retained to preserve the original claim representation and existing records.
    material_name: Mapped[str] = mapped_column(String(100), nullable=False)
    percentage: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    source_url: Mapped[str] = mapped_column(Text, nullable=False)
    raw_evidence: Mapped[str | None] = mapped_column(Text)
    evidence_type: Mapped[str] = mapped_column(
        String(40), nullable=False, default="other"
    )
    confidence: Mapped[Decimal | None] = mapped_column(Numeric(4, 3))
    verification_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="unverified"
    )
    retrieved_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    product: Mapped[Product] = relationship(back_populates="material_evidence")
    material: Mapped[Material] = relationship(back_populates="evidence")
