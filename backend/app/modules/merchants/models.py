from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import DateTime, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Merchant(Base):
    __tablename__ = "merchants"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    website: Mapped[str | None] = mapped_column(Text)
    contact_email: Mapped[str | None] = mapped_column(String(320))
    contact_phone: Mapped[str | None] = mapped_column(String(40))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    listings: Mapped[list[ProductListing]] = relationship(back_populates="merchant")
    locations: Mapped[list[MerchantLocation]] = relationship(
        back_populates="merchant",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="MerchantLocation.name, MerchantLocation.id",
    )

    @property
    def address(self) -> str | None:
        return self.locations[0].address if self.locations else None

    @property
    def city(self) -> str | None:
        return self.locations[0].city if self.locations else None

    @property
    def region(self) -> str | None:
        return self.locations[0].state if self.locations else None

    @property
    def country(self) -> str | None:
        return self.locations[0].country if self.locations else None

    @property
    def latitude(self) -> Decimal | None:
        return self.locations[0].latitude if self.locations else None

    @property
    def longitude(self) -> Decimal | None:
        return self.locations[0].longitude if self.locations else None
