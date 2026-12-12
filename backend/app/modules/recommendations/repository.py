from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.modules.catalogue.models import Product, ProductListing
from app.modules.recommendations.models import ProductRecommendation
from app.modules.recommendations.schemas import ProductRecommendationCreate


def create_product_recommendation(
    session: Session,
    product_id: UUID,
    data: ProductRecommendationCreate,
) -> ProductRecommendation:
    recommendation = ProductRecommendation(
        product_id=product_id, **data.model_dump()
    )
    session.add(recommendation)
    session.commit()
    loaded = get_product_recommendation(session, recommendation.id)
    if loaded is None:
        raise RuntimeError("Created recommendation could not be reloaded.")
    return loaded


def get_product_recommendation(
    session: Session, recommendation_id: UUID
) -> ProductRecommendation | None:
    return session.scalar(
        select(ProductRecommendation)
        .where(ProductRecommendation.id == recommendation_id)
        .options(
            joinedload(ProductRecommendation.recommended_product).options(
                selectinload(Product.images),
                selectinload(Product.listings).joinedload(ProductListing.merchant),
            )
        )
    )


def list_product_recommendations(
    session: Session,
    product_id: UUID,
    *,
    recommendation_type: str | None,
    limit: int,
    offset: int,
) -> tuple[Sequence[ProductRecommendation], int]:
    filters = [ProductRecommendation.product_id == product_id]
    if recommendation_type is not None:
        filters.append(ProductRecommendation.recommendation_type == recommendation_type)
    total = (
        session.scalar(
            select(func.count())
            .select_from(ProductRecommendation)
            .where(*filters)
        )
        or 0
    )
    recommendations = session.scalars(
        select(ProductRecommendation)
        .where(*filters)
        .options(
            joinedload(ProductRecommendation.recommended_product).options(
                selectinload(Product.images),
                selectinload(Product.listings).joinedload(ProductListing.merchant),
            )
        )
        .order_by(ProductRecommendation.score.desc().nullslast(), ProductRecommendation.id)
        .limit(limit)
        .offset(offset)
    ).all()
    return recommendations, total
