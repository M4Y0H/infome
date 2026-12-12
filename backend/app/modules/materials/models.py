from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from app.db.session import Base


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
            "('manufacturer_label', 'manufacturer_specification', 'retailer_description', "
            "'garment_label_ocr', 'merchant_submission', 'manual_verification', "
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
    material_name: Mapped[str] = mapped_column(String(100), nullable=False)
    component: Mapped[str | None] = mapped_column(String(120))
    percentage: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    source_url: Mapped[str | None] = mapped_column(Text)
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
