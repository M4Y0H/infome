from collections.abc import Iterator
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.api.dependencies import get_db
from app.modules.catalogue.models import Product
from app.modules.materials.models import Material, MaterialEvidence
from app.main import app


@pytest.fixture
def api_client(sqlite_engine: Engine) -> Iterator[tuple[TestClient, Engine]]:
    def override_get_db() -> Iterator[Session]:
        with Session(sqlite_engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            yield client, sqlite_engine
    finally:
        app.dependency_overrides.pop(get_db, None)


def test_product_create_retrieve_filter_and_paginate(
    api_client: tuple[TestClient, Engine],
) -> None:
    client, _ = api_client
    first = client.post(
        "/api/v1/products",
        json={
            "name": "  Linen shirt ",
            "description": "Lightweight shirt",
            "category": "Tops",
            "brand": "Example",
            "images": [
                {
                    "image_url": "https://images.example/shirt.jpg",
                    "alt_text": "Front view",
                    "position": 1,
                },
                {
                    "image_url": "https://images.example/shirt-back.jpg",
                    "alt_text": "Back view",
                    "position": 0,
                }
            ],
        },
    )
    second = client.post(
        "/api/v1/products",
        json={"name": "Linen trousers", "category": "Tops", "brand": "Example"},
    )
    client.post(
        "/api/v1/products",
        json={"name": "Leather shoes", "category": "Shoes"},
    )

    assert first.status_code == 201
    assert second.status_code == 201
    first_data = first.json()
    assert first_data["name"] == "Linen shirt"
    assert [image["alt_text"] for image in first_data["images"]] == [
        "Back view",
        "Front view",
    ]

    filtered = client.get(
        "/api/v1/products",
        params={"category": "Tops", "name": "linen", "limit": 1, "offset": 1},
    )
    first_page = client.get(
        "/api/v1/products",
        params={"category": "Tops", "name": "linen", "limit": 1, "offset": 0},
    )
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 2
    assert len(filtered.json()["items"]) == 1
    assert first_page.json()["items"][0]["id"] != filtered.json()["items"][0]["id"]

    retrieved = client.get(f"/api/v1/products/{first_data['id']}")
    assert retrieved.status_code == 200
    assert retrieved.json()["brand"] == "Example"


def test_product_validation_and_not_found(api_client: tuple[TestClient, Engine]) -> None:
    client, _ = api_client

    invalid = client.post("/api/v1/products", json={"name": "   "})
    missing = client.get("/api/v1/products/00000000-0000-0000-0000-000000000001")
    invalid_limit = client.get("/api/v1/products?limit=0")

    assert invalid.status_code == 422
    assert missing.status_code == 404
    assert invalid_limit.status_code == 422


def test_category_specific_attributes_and_recommendations(
    api_client: tuple[TestClient, Engine],
) -> None:
    client, _ = api_client
    category = client.post(
        "/api/v1/categories",
        json={
            "name": "Footwear",
            "attributes_schema": {"shoe_size": {"type": "number"}},
        },
    )
    missing_parent = client.post(
        "/api/v1/categories",
        json={
            "name": "Orphan category",
            "parent_id": "00000000-0000-0000-0000-000000000001",
        },
    )
    child = client.post(
        "/api/v1/categories",
        json={"name": "Sneakers", "parent_id": category.json()["id"]},
    )
    product = client.post(
        "/api/v1/products",
        json={
            "name": "Everyday sneaker",
            "category_id": child.json()["id"],
            "attributes": {"shoe_size": 42, "sole_material": "rubber"},
        },
    )
    alternative = client.post(
        "/api/v1/products",
        json={"name": "Alternative sneaker"},
    )

    assert category.status_code == 201
    assert missing_parent.status_code == 404
    assert missing_parent.json()["detail"] == "Parent category not found."
    assert child.status_code == 201
    assert product.status_code == 201
    assert product.json()["category"] == "Sneakers"
    assert product.json()["attributes"]["shoe_size"] == 42

    recommendation = client.post(
        f"/api/v1/products/{product.json()['id']}/recommendations",
        json={
            "recommended_product_id": alternative.json()["id"],
            "recommendation_type": "alternative",
        },
    )
    listed_recommendations = client.get(
        f"/api/v1/products/{product.json()['id']}/recommendations"
    )

    assert recommendation.status_code == 201
    assert recommendation.json()["source"] == "curated"
    assert recommendation.json()["score"] is None
    assert listed_recommendations.json()["total"] == 1
    assert listed_recommendations.json()["items"][0]["recommended_product"]["name"] == (
        "Alternative sneaker"
    )


def test_merchant_create_retrieve_and_paginate(
    api_client: tuple[TestClient, Engine],
) -> None:
    client, _ = api_client
    created = client.post(
        "/api/v1/merchants",
        json={
            "name": "Lagos Store",
            "website": "https://store.example",
            "city": "Lagos",
            "country": "Nigeria",
            "latitude": 6.5244,
            "longitude": 3.3792,
            "contact_email": "hello@store.example",
        },
    )

    assert created.status_code == 201
    merchant = created.json()
    assert merchant["city"] == "Lagos"
    assert client.get(f"/api/v1/merchants/{merchant['id']}").status_code == 200

    second = client.post("/api/v1/merchants", json={"name": "Abuja Store"})
    assert second.status_code == 201
    page = client.get("/api/v1/merchants?limit=1&offset=1")
    assert page.status_code == 200
    assert page.json()["total"] == 2
    assert len(page.json()["items"]) == 1


def test_branch_locations_support_city_search_and_keep_distance_unknown(
    api_client: tuple[TestClient, Engine],
) -> None:
    client, _ = api_client
    merchant = client.post(
        "/api/v1/merchants",
        json={
            "name": "Style House",
            "locations": [
                {
                    "name": "Ikeja Branch",
                    "address": "12 Allen Avenue",
                    "city": "Lagos",
                    "town": "Ikeja",
                    "state": "Lagos",
                    "country": "Nigeria",
                    "latitude": 6.6018,
                    "longitude": 3.3515,
                }
            ],
        },
    )
    merchant_id = merchant.json()["id"]
    second_location = client.post(
        f"/api/v1/merchants/{merchant_id}/locations",
        json={
            "name": "Victoria Island Branch",
            "city": "Lagos",
            "state": "Lagos",
            "country": "Nigeria",
        },
    )
    product = client.post(
        "/api/v1/products", json={"name": "Leather handbag"}
    ).json()
    listing = client.post(
        f"/api/v1/products/{product['id']}/listings",
        json={
            "merchant_id": merchant_id,
            "location_id": merchant.json()["locations"][0]["id"],
            "product_url": "https://style.example/handbag",
            "availability": "in_stock",
        },
    )

    city_search = client.get(
        "/api/v1/discovery/nearby",
        params={"city_or_town": "Lagos", "query": "handbag"},
    )
    town_search = client.get(
        "/api/v1/discovery/nearby",
        params={"city_or_town": "Ikeja"},
    )
    town_stores = client.get(
        "/api/v1/discovery/nearby/stores",
        params={"city_or_town": "Ikeja"},
    )
    invalid_coordinates = client.get(
        "/api/v1/discovery/nearby", params={"latitude": 6.5}
    )
    unavailable_gps = client.get(
        "/api/v1/discovery/nearby",
        params={"latitude": 6.5, "longitude": 3.3},
    )

    assert merchant.status_code == 201
    assert len(merchant.json()["locations"]) == 1
    assert second_location.status_code == 201
    assert listing.status_code == 201
    assert city_search.status_code == 200
    assert city_search.json()["total"] == 1
    assert city_search.json()["items"][0]["distance_meters"] is None
    assert town_search.status_code == 200
    assert town_search.json()["total"] == 1
    assert town_search.json()["items"][0]["distance_meters"] is None
    assert town_stores.status_code == 200
    assert town_stores.json()["total"] == 1
    assert town_stores.json()["items"][0]["location"]["name"] == "Ikeja Branch"
    assert town_stores.json()["items"][0]["distance_meters"] is None
    assert invalid_coordinates.status_code == 422
    assert unavailable_gps.status_code == 503


def test_merchant_coordinates_must_be_paired(
    api_client: tuple[TestClient, Engine],
) -> None:
    client, _ = api_client

    response = client.post(
        "/api/v1/merchants",
        json={"name": "Unlocated Store", "latitude": 6.5},
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "endpoint",
    ["/api/v1/discovery/nearby", "/api/v1/discovery/nearby/stores"],
)
def test_discovery_handlers_validate_location_consistently(
    api_client: tuple[TestClient, Engine], endpoint: str
) -> None:
    client, _ = api_client

    missing_location = client.get(endpoint)
    incomplete_coordinates = client.get(endpoint, params={"latitude": 6.5})
    unavailable_gps = client.get(
        endpoint, params={"latitude": 6.5, "longitude": 3.3}
    )

    assert missing_location.status_code == 422
    assert missing_location.json()["detail"] == (
        "Provide either GPS coordinates or a city/town."
    )
    assert incomplete_coordinates.status_code == 422
    assert incomplete_coordinates.json()["detail"] == (
        "latitude and longitude must be provided together."
    )
    assert unavailable_gps.status_code == 503
    assert unavailable_gps.json()["detail"] == (
        "GPS nearby search requires the PostGIS database."
    )


def test_listing_create_update_conflict_and_delete(
    api_client: tuple[TestClient, Engine],
) -> None:
    client, _ = api_client
    product = client.post("/api/v1/products", json={"name": "Cotton top"}).json()
    merchant = client.post("/api/v1/merchants", json={"name": "Market"}).json()
    listing_url = f"/api/v1/products/{product['id']}/listings"
    created = client.post(
        listing_url,
        json={
            "merchant_id": merchant["id"],
            "product_url": "https://market.example/cotton-top",
            "price_minor": 125000,
            "availability": "in_stock",
        },
    )

    assert created.status_code == 201
    listing = created.json()
    assert listing["currency"] == "NGN"
    assert listing["merchant"]["name"] == "Market"
    assert client.post(listing_url, json={
        "merchant_id": merchant["id"],
        "product_url": "https://market.example/cotton-top",
    }).status_code == 409

    updated = client.patch(
        f"/api/v1/listings/{listing['id']}",
        json={"price_minor": 130000, "currency": "USD", "availability": "preorder"},
    )
    assert updated.status_code == 200
    assert updated.json()["price_minor"] == 130000
    assert updated.json()["currency"] == "USD"
    assert updated.json()["availability"] == "preorder"
    assert client.get(listing_url).json()["total"] == 1
    filtered_products = client.get(
        "/api/v1/products",
        params={"merchant_id": merchant["id"], "availability": "preorder"},
    )
    assert filtered_products.json()["total"] == 1

    deleted = client.delete(f"/api/v1/listings/{listing['id']}")
    assert deleted.status_code == 204
    assert client.get(f"/api/v1/listings/{listing['id']}").status_code == 404


def test_listing_rejects_missing_references_and_invalid_updates(
    api_client: tuple[TestClient, Engine],
) -> None:
    client, _ = api_client
    product = client.post("/api/v1/products", json={"name": "Cotton top"}).json()
    bad_merchant = client.post(
        f"/api/v1/products/{product['id']}/listings",
        json={
            "merchant_id": "00000000-0000-0000-0000-000000000001",
            "product_url": "https://market.example/cotton-top",
        },
    )
    invalid_price = client.post(
        "/api/v1/products/00000000-0000-0000-0000-000000000002/listings",
        json={
            "merchant_id": "00000000-0000-0000-0000-000000000001",
            "product_url": "https://market.example/cotton-top",
            "price_minor": -10,
        },
    )
    empty_update = client.patch(
        "/api/v1/listings/00000000-0000-0000-0000-000000000003",
        json={},
    )

    assert bad_merchant.status_code == 404
    assert invalid_price.status_code == 422
    assert empty_update.status_code == 422


def test_material_composition_and_evidence_retain_conflicting_sources(
    api_client: tuple[TestClient, Engine],
) -> None:
    client, engine = api_client
    with Session(engine) as session:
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
                    verification_status="verified",
                ),
                MaterialEvidence(
                    material=material,
                    material_name="Cotton",
                    percentage=Decimal("80.00"),
                    source_url="https://retailer.example/product",
                    raw_evidence="Cotton blend",
                    evidence_type="retailer_description",
                ),
            ]
        )
        session.add(product)
        session.commit()
        product_id = product.id
        material_id = material.id

    product_materials = client.get(f"/api/v1/products/{product_id}/materials")
    material_response = client.get(f"/api/v1/materials/{material_id}")
    evidence_response = client.get(f"/api/v1/materials/{material_id}/evidence")
    material_page = client.get("/api/v1/materials")

    assert product_materials.status_code == 200
    assert {item["percentage"] for item in product_materials.json()} == {
        "100.00",
        "80.00",
    }
    assert material_response.json()["name"] == "Cotton"
    assert evidence_response.status_code == 200
    assert len(evidence_response.json()) == 2
    assert {
        item["source_url"] for item in evidence_response.json()
    } == {
        "https://brand.example/materials",
        "https://retailer.example/product",
    }
    assert material_page.json()["total"] == 1
