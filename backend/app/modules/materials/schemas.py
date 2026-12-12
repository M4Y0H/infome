from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict


EvidenceType = Literal[
    "manufacturer_label",
    "manufacturer_specification",
    "retailer_description",
    "garment_label_ocr",
    "merchant_submission",
    "manual_verification",
    "ai_guess",
    "legacy_claim",
    "other",
]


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
    component: str | None
    percentage: Decimal | None
    source_url: str | None
    raw_evidence: str | None
    evidence_type: EvidenceType
    confidence: Decimal | None
    verification_status: str
    retrieved_at: datetime
