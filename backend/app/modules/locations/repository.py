from collections.abc import Sequence
from typing import Any
from uuid import UUID

from sqlalchemy import func, update
from sqlalchemy.orm import Session

from app.modules.locations.models import MerchantLocation
from app.modules.locations.schemas import MerchantLocationCreate
from app.modules.merchants.models import Merchant


def get_merchant_location(
    session: Session, location_id: UUID
) -> MerchantLocation | None:
    return session.get(MerchantLocation, location_id)


def add_merchant_location(
    session: Session, merchant: Merchant, data: MerchantLocationCreate
) -> MerchantLocation:
    location = MerchantLocation(merchant=merchant, **location_fields(data))
    session.add(location)
    session.commit()
    session.refresh(location)
    update_location_geography(session, [location])
    return location


def location_fields(data: MerchantLocationCreate) -> dict[str, Any]:
    fields = data.model_dump(exclude={"region"})
    fields["state"] = data.state or data.region
    return fields


def update_location_geography(
    session: Session, locations: Sequence[MerchantLocation]
) -> None:
    if session.get_bind().dialect.name != "postgresql":
        return
    for location in locations:
        if location.latitude is None or location.longitude is None:
            continue
        point = (
            func.ST_SetSRID(
                func.ST_MakePoint(location.longitude, location.latitude), 4326
            )
            .cast(MerchantLocation.location.type)
        )
        session.execute(
            update(MerchantLocation)
            .where(MerchantLocation.id == location.id)
            .values(location=point)
        )
    session.commit()
