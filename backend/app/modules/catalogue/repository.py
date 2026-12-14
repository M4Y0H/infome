from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import and_, func, or_, select
from sqlalchemy.sql.elements import ColumnElement
from sqlalchemy.orm import Session, joinedload, selectinload

from app.modules.catalogue.models import (
    Product,
    ProductCategory,
    ProductImage,
    ProductListing,
)
from app.modules.catalogue.schemas import (
    ProductCategoryCreate,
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
        match = f"%{name}%"
        filters.append(
            or_(
                Product.name.ilike(match),
                Product.description.ilike(match),
                Product.brand.ilike(match),
            )
        )
    if category:
        filters.append(
            or_(
                Product.category == category,
                Product.category_node.has(ProductCategory.name == category),
            )
        )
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
    category_node = None
    if data.category_id is not None:
        category_node = session.get(ProductCategory, data.category_id)
        if category_node is None:
            raise ValueError("Product category does not exist.")
        if data.category and category_node.name != data.category:
            raise ValueError("category and category_id refer to different categories.")
    elif data.category:
        category_node = session.scalar(
            select(ProductCategory).where(
                func.lower(ProductCategory.name) == data.category.strip().lower(),
                ProductCategory.parent_id.is_(None),
            )
        )
        if category_node is None:
            category_node = ProductCategory(name=data.category)
            session.add(category_node)
            session.flush()
    product_data["category_id"] = category_node.id if category_node else None
    product_data["category"] = category_node.name if category_node else data.category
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


def create_product_category(
    session: Session, data: ProductCategoryCreate
) -> ProductCategory:
    category = ProductCategory(**data.model_dump())
    session.add(category)
    session.commit()
    session.refresh(category)
    return category


def get_product_category(
    session: Session, category_id: UUID
) -> ProductCategory | None:
    return session.get(ProductCategory, category_id)


def list_product_categories(
    session: Session, *, limit: int, offset: int
) -> tuple[Sequence[ProductCategory], int]:
    total = session.scalar(select(func.count()).select_from(ProductCategory)) or 0
    categories = session.scalars(
        select(ProductCategory)
        .order_by(ProductCategory.parent_id, ProductCategory.name, ProductCategory.id)
        .limit(limit)
        .offset(offset)
    ).all()
    return categories, total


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
