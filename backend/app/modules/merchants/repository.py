from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.modules.locations.models import MerchantLocation
from app.modules.locations.repository import location_fields, update_location_geography
from app.modules.locations.schemas import MerchantLocationCreate
from app.modules.merchants.models import Merchant
from app.modules.merchants.schemas import MerchantCreate


def list_merchants(
    session: Session, *, limit: int, offset: int
) -> tuple[Sequence[Merchant], int]:
    total = session.scalar(select(func.count()).select_from(Merchant)) or 0
    merchants = session.scalars(
        select(Merchant)
        .options(selectinload(Merchant.locations))
        .order_by(Merchant.name, Merchant.id)
        .limit(limit)
        .offset(offset)
    ).all()
    return merchants, total


def get_merchant(session: Session, merchant_id: UUID) -> Merchant | None:
    return session.scalar(
        select(Merchant)
        .where(Merchant.id == merchant_id)
        .options(selectinload(Merchant.locations))
    )


def create_merchant(session: Session, data: MerchantCreate) -> Merchant:
    merchant_data = data.model_dump(
        exclude={
            "locations",
            "address",
            "city",
            "region",
            "country",
            "latitude",
            "longitude",
        }
    )
    if data.website is not None:
        merchant_data["website"] = str(data.website)
    merchant = Merchant(**merchant_data)
    location_data = list(data.locations)
    legacy_location_fields = (
        data.address,
        data.city,
        data.region,
        data.country,
        data.latitude,
        data.longitude,
    )
    if not location_data and any(value is not None for value in legacy_location_fields):
        location_data.append(
            MerchantLocationCreate(
                name=data.name,
                address=data.address,
                city=data.city,
                state=data.region,
                country=data.country,
                latitude=data.latitude,
                longitude=data.longitude,
                contact_email=data.contact_email,
                contact_phone=data.contact_phone,
            )
        )
    merchant.locations = [
        MerchantLocation(merchant=merchant, **location_fields(location))
        for location in location_data
    ]
    session.add(merchant)
    session.commit()
    loaded_merchant = get_merchant(session, merchant.id)
    if loaded_merchant is None:
        raise RuntimeError("Created merchant could not be reloaded.")
    update_location_geography(session, loaded_merchant.locations)
    return loaded_merchant
