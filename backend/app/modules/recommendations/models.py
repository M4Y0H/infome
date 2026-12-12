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
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class ProductRecommendation(Base):
    __tablename__ = "product_recommendations"
    __table_args__ = (
        CheckConstraint(
            "score IS NULL OR (score >= 0 AND score <= 1)",
            name="ck_product_recommendations_score_range",
        ),
        CheckConstraint(
            "product_id <> recommended_product_id",
            name="ck_product_recommendations_not_self",
        ),
        UniqueConstraint(
            "product_id",
            "recommended_product_id",
            "recommendation_type",
            name="uq_product_recommendations_pair_type",
        ),
        Index("ix_product_recommendations_product_type", "product_id", "recommendation_type"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    product_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("products.id", ondelete="CASCADE"), nullable=False
    )
    recommended_product_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("products.id", ondelete="CASCADE"), nullable=False
    )
    recommendation_type: Mapped[str] = mapped_column(String(40), nullable=False)
    score: Mapped[Decimal | None] = mapped_column(Numeric(4, 3))
    source: Mapped[str] = mapped_column(
        String(40), nullable=False, default="curated", server_default=text("'curated'")
    )
    rationale: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    product: Mapped[Product] = relationship(
        foreign_keys=[product_id], back_populates="recommendations"
    )
    recommended_product: Mapped[Product] = relationship(
        foreign_keys=[recommended_product_id]
    )
