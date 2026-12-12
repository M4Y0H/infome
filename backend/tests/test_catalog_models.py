from collections.abc import Iterator
from decimal import Decimal
from sqlite3 import Connection as SQLiteConnection
from uuid import UUID, uuid4

import pytest
from sqlalchemy import create_engine, event, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.session import Base
from app.modules.catalogue.models import Product, ProductCategory, ProductListing
from app.modules.materials.models import Material, MaterialEvidence
from app.modules.merchants.models import Merchant


@pytest.fixture
def db_session() -> Iterator[Session]:
    engine = create_engine("sqlite://")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(
        dbapi_connection: SQLiteConnection, connection_record: object
    ) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    engine.dispose()


def test_product_supports_independent_listings_from_multiple_merchants(
    db_session: Session,
) -> None:
    product = Product(name="Linen shirt", category="Tops", brand="Example")
    first_merchant = Merchant(name="Market One", website="https://one.example")
    second_merchant = Merchant(name="Market Two", website="https://two.example")
    product.listings.extend(
        [
            ProductListing(
                merchant=first_merchant,
                product_url="https://one.example/linen-shirt",
                price_minor=2500000,
                availability="in_stock",
            ),
            ProductListing(
                merchant=second_merchant,
                product_url="https://two.example/linen-shirt",
                price_minor=2750000,
                currency="USD",
                availability="out_of_stock",
            ),
        ]
    )
    db_session.add(product)
    db_session.commit()

    loaded_product = db_session.get(Product, product.id)
    assert loaded_product is not None
    assert len(loaded_product.listings) == 2
    assert {listing.merchant.name for listing in loaded_product.listings} == {
        "Market One",
        "Market Two",
    }
    assert {listing.price_minor for listing in loaded_product.listings} == {
        2500000,
        2750000,
    }
    assert loaded_product.price_minor is None


def test_product_category_hierarchy_and_attributes_are_extensible(
    db_session: Session,
) -> None:
    footwear = ProductCategory(
        name="Footwear",
        attributes_schema={"shoe_size": {"type": "number"}},
    )
    sneakers = ProductCategory(name="Sneakers", parent=footwear)
    product = Product(
        name="Leather sneaker",
        category="Sneakers",
        category_node=sneakers,
        attributes={"shoe_size": 42, "upper_material": "leather"},
    )
    db_session.add(product)
    db_session.commit()

    loaded_product = db_session.get(Product, product.id)
    assert loaded_product is not None
    assert loaded_product.category_node is not None
    assert loaded_product.category_node.parent is not None
    assert loaded_product.category_node.parent.name == "Footwear"
    assert loaded_product.attributes["shoe_size"] == 42


def test_conflicting_material_claims_keep_independent_evidence(
    db_session: Session,
) -> None:
    product = Product(name="Cotton shirt")
    material = Material(name="Cotton")
    product.material_evidence.extend(
        [
            MaterialEvidence(
                material=material,
                material_name="Cotton",
                percentage=Decimal("100.00"),
                source_url="https://brand.example/materials",
                raw_evidence="100% cotton",
                evidence_type="manufacturer_label",
                confidence=Decimal("0.990"),
                verification_status="verified",
                component="main body",
            ),
            MaterialEvidence(
                material=material,
                material_name="Cotton",
                percentage=Decimal("80.00"),
                source_url="https://retailer.example/product",
                raw_evidence="Cotton blend",
                evidence_type="retailer_description",
                confidence=Decimal("0.700"),
                component="lining",
            ),
            MaterialEvidence(
                material=material,
                material_name="Cotton",
                source_url=None,
                raw_evidence="Cotton strap",
                evidence_type="merchant_submission",
                component="strap",
            ),
        ]
    )
    db_session.add(product)
    db_session.commit()

    claims = db_session.scalars(
        select(MaterialEvidence).where(MaterialEvidence.product_id == product.id)
    ).all()
    assert len(claims) == 3
    assert {claim.percentage for claim in claims} == {
        None,
        Decimal("100.00"),
        Decimal("80.00"),
    }
    assert {claim.source_url for claim in claims} == {
        None,
        "https://brand.example/materials",
        "https://retailer.example/product",
    }


def test_ai_guess_cannot_be_marked_verified(db_session: Session) -> None:
    product = Product(name="Unverified shirt")
    material = Material(name="Rayon")
    claim = MaterialEvidence(
        product=product,
        material=material,
        material_name="Rayon",
        source_url="https://example.test/image",
        evidence_type="ai_guess",
        verification_status="verified",
    )
    db_session.add(claim)

    with pytest.raises(IntegrityError):
        db_session.flush()


def test_material_names_are_unique_ignoring_case_and_surrounding_spaces(
    db_session: Session,
) -> None:
    db_session.add_all(
        [Material(name="Cotton"), Material(name=" cotton ")]
    )

    with pytest.raises(IntegrityError):
        db_session.flush()


def test_product_listing_has_required_foreign_keys(db_session: Session) -> None:
    listing = ProductListing(
        id=uuid4(),
        product_id=UUID(int=1),
        merchant_id=UUID(int=2),
        product_url="https://merchant.example/item",
    )
    db_session.add(listing)

    with pytest.raises(IntegrityError):
        db_session.flush()
