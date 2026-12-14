import os
from collections.abc import Iterator
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.db import models as registered_models  # noqa: F401
from app.modules.catalogue.models import Product, ProductListing
from app.modules.locations.models import MerchantLocation
from app.modules.merchants.models import Merchant
from app.modules.search import repository


@pytest.fixture
def postgres_session() -> Iterator[Session]:
    database_url = os.getenv("POSTGRES_TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("Set POSTGRES_TEST_DATABASE_URL to run PostGIS integration tests.")

    engine = create_engine(database_url)
    if engine.dialect.name != "postgresql":
        engine.dispose()
        pytest.fail("POSTGRES_TEST_DATABASE_URL must use PostgreSQL.")

    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        if transaction.is_active:
            transaction.rollback()
        connection.close()
        engine.dispose()


def test_city_search_returns_locations_without_a_distance_column(
    postgres_session: Session,
) -> None:
    merchant = Merchant(name=f"PostGIS city search {uuid4()}")
    location = MerchantLocation(
        merchant=merchant,
        name="Local branch",
        city="Integration City",
        town="Integration Town",
        country="Test Country",
        latitude=Decimal("6.550000"),
        longitude=Decimal("3.380000"),
    )
    postgres_session.add(merchant)
    postgres_session.flush()
    postgres_session.execute(
        text(
            """
            UPDATE merchant_locations
            SET location = ST_SetSRID(ST_MakePoint(:longitude, :latitude), 4326)::geography
            WHERE id = :location_id
            """
        ),
        {
            "longitude": location.longitude,
            "latitude": location.latitude,
            "location_id": location.id,
        },
    )
    product = Product(name=f"PostGIS city product {uuid4()}")
    listing = ProductListing(
        product=product,
        merchant=merchant,
        location=location,
        product_url=f"https://integration.example/{uuid4()}",
        availability="in_stock",
    )
    postgres_session.add(listing)
    postgres_session.flush()

    locations, total = repository.search_nearby_stores(
        postgres_session,
        latitude=None,
        longitude=None,
        city="Integration Town",
        country="Test Country",
        query=None,
        limit=10,
        offset=0,
    )

    assert total == 1
    assert len(locations) == 1
    result, distance_meters = locations[0]
    assert result.id == location.id
    assert result.merchant.id == merchant.id
    assert result.merchant.name == merchant.name
    assert distance_meters is None

    products, product_total = repository.search_nearby_products(
        postgres_session,
        latitude=None,
        longitude=None,
        city="Integration Town",
        country="Test Country",
        query=product.name,
        limit=10,
        offset=0,
    )

    assert product_total == 1
    assert len(products) == 1
    product_result, product_distance_meters = products[0]
    assert product_result.id == listing.id
    assert product_result.product.name == product.name
    assert product_result.merchant.id == merchant.id
    assert product_result.location is not None
    assert product_result.location.id == location.id
    assert product_distance_meters is None
