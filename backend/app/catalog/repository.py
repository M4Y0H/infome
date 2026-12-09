from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import and_, func, select
from sqlalchemy.sql.elements import ColumnElement
from sqlalchemy.orm import Session, joinedload, selectinload

from app.catalog.models import (
    Material,
    MaterialEvidence,
    Merchant,
    Product,
    ProductImage,
    ProductListing,
)
from app.catalog.schemas import (
    MerchantCreate,
    ProductCreate,
    ProductListingCreate,
    ProductListingUpdate,
)


def _product_filters(
    *,
    name: str | None,
    category: str | None,
    brand: str | None,
    merchant_id: UUID | None,
    availability: str | None,
) -> list[ColumnElement[bool]]:
    filters: list[ColumnElement[bool]] = []
    if name:
        filters.append(Product.name.ilike(f"%{name}%"))
    if category:
        filters.append(Product.category == category)
    if brand:
        filters.append(Product.brand == brand)
    listing_filters = []
    if merchant_id is not None:
        listing_filters.append(ProductListing.merchant_id == merchant_id)
    if availability is not None:
        listing_filters.append(ProductListing.availability == availability)
    if listing_filters:
        filters.append(Product.listings.any(and_(*listing_filters)))
    return filters


def list_products(
    session: Session,
    *,
    name: str | None,
    category: str | None,
    brand: str | None,
    merchant_id: UUID | None,
    availability: str | None,
    limit: int,
    offset: int,
) -> tuple[Sequence[Product], int]:
    filters = _product_filters(
        name=name,
        category=category,
        brand=brand,
        merchant_id=merchant_id,
        availability=availability,
    )
    total = session.scalar(select(func.count()).select_from(Product).where(*filters)) or 0
    products = session.scalars(
        select(Product)
        .where(*filters)
        .options(
            selectinload(Product.images),
            selectinload(Product.listings).joinedload(ProductListing.merchant),
        )
        .order_by(Product.created_at.desc(), Product.id)
        .limit(limit)
        .offset(offset)
    ).all()
    return products, total


def get_product(session: Session, product_id: UUID) -> Product | None:
    return session.scalar(
        select(Product)
        .where(Product.id == product_id)
        .options(
            selectinload(Product.images),
            selectinload(Product.listings).joinedload(ProductListing.merchant),
        )
    )


def create_product(session: Session, data: ProductCreate) -> Product:
    product_data = data.model_dump(exclude={"images"})
    product = Product(**product_data)
    product.images = [
        ProductImage(
            image_url=str(image.image_url),
            alt_text=image.alt_text,
            position=image.position,
        )
        for image in data.images
    ]
    session.add(product)
    session.commit()
    created_product = get_product(session, product.id)
    if created_product is None:
        raise RuntimeError("Created product could not be reloaded.")
    return created_product


def list_merchants(
    session: Session, *, limit: int, offset: int
) -> tuple[Sequence[Merchant], int]:
    total = session.scalar(select(func.count()).select_from(Merchant)) or 0
    merchants = session.scalars(
        select(Merchant)
        .order_by(Merchant.name, Merchant.id)
        .limit(limit)
        .offset(offset)
    ).all()
    return merchants, total


def get_merchant(session: Session, merchant_id: UUID) -> Merchant | None:
    return session.get(Merchant, merchant_id)


def create_merchant(session: Session, data: MerchantCreate) -> Merchant:
    merchant_data = data.model_dump()
    if data.website is not None:
        merchant_data["website"] = str(data.website)
    merchant = Merchant(**merchant_data)
    session.add(merchant)
    session.commit()
    session.refresh(merchant)
    return merchant


def list_product_listings(
    session: Session,
    product_id: UUID,
    *,
    limit: int,
    offset: int,
) -> tuple[Sequence[ProductListing], int]:
    total = (
        session.scalar(
            select(func.count())
            .select_from(ProductListing)
            .where(ProductListing.product_id == product_id)
        )
        or 0
    )
    listings = session.scalars(
        select(ProductListing)
        .where(ProductListing.product_id == product_id)
        .options(joinedload(ProductListing.merchant))
        .order_by(ProductListing.created_at.desc(), ProductListing.id)
        .limit(limit)
        .offset(offset)
    ).all()
    return listings, total


def get_product_listing(
    session: Session, listing_id: UUID
) -> ProductListing | None:
    return session.scalar(
        select(ProductListing)
        .where(ProductListing.id == listing_id)
        .options(joinedload(ProductListing.merchant))
    )


def create_product_listing(
    session: Session, product_id: UUID, data: ProductListingCreate
) -> ProductListing:
    listing_data = data.model_dump()
    listing_data["product_url"] = str(data.product_url)
    listing = ProductListing(product_id=product_id, **listing_data)
    session.add(listing)
    session.commit()
    created_listing = get_product_listing(session, listing.id)
    if created_listing is None:
        raise RuntimeError("Created listing could not be reloaded.")
    return created_listing


def update_product_listing(
    session: Session, listing: ProductListing, data: ProductListingUpdate
) -> ProductListing:
    changes = data.model_dump(exclude_unset=True)
    if data.product_url is not None:
        changes["product_url"] = str(data.product_url)
    for field, value in changes.items():
        setattr(listing, field, value)
    session.commit()
    updated_listing = get_product_listing(session, listing.id)
    if updated_listing is None:
        raise RuntimeError("Updated listing could not be reloaded.")
    return updated_listing


def delete_product_listing(session: Session, listing: ProductListing) -> None:
    session.delete(listing)
    session.commit()


def get_product_material_evidence(
    session: Session, product_id: UUID
) -> Sequence[MaterialEvidence]:
    return session.scalars(
        select(MaterialEvidence)
        .where(MaterialEvidence.product_id == product_id)
        .order_by(MaterialEvidence.material_name, MaterialEvidence.retrieved_at.desc())
    ).all()


def list_materials(
    session: Session, *, limit: int, offset: int
) -> tuple[Sequence[Material], int]:
    total = session.scalar(select(func.count()).select_from(Material)) or 0
    materials = session.scalars(
        select(Material).order_by(Material.name, Material.id).limit(limit).offset(offset)
    ).all()
    return materials, total


def get_material(session: Session, material_id: UUID) -> Material | None:
    return session.get(Material, material_id)


def list_material_evidence(
    session: Session, material_id: UUID
) -> Sequence[MaterialEvidence]:
    return session.scalars(
        select(MaterialEvidence)
        .where(MaterialEvidence.material_id == material_id)
        .order_by(MaterialEvidence.retrieved_at.desc(), MaterialEvidence.id)
    ).all()
