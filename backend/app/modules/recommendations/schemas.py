from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.modules.catalogue.schemas import ProductRead


RecommendationType = Annotated[
    str, StringConstraints(min_length=1, max_length=40, pattern=r"^[a-z][a-z0-9_]*$")
]


class ProductRecommendationCreate(BaseModel):
    recommended_product_id: UUID
    recommendation_type: RecommendationType
    score: Decimal | None = Field(default=None, ge=0, le=1)
    source: Annotated[
        str, StringConstraints(min_length=1, max_length=40, strip_whitespace=True)
    ] = "curated"
    rationale: str | None = None


class ProductRecommendationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    product_id: UUID
    recommended_product_id: UUID
    recommendation_type: str
    score: Decimal | None
    source: str
    rationale: str | None
    created_at: datetime
    recommended_product: ProductRead


class ProductRecommendationPage(BaseModel):
    items: list[ProductRecommendationRead]
    total: int
    limit: int
    offset: int
