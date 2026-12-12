# Architecture

Infome is a modular monolith in a monorepo. Next.js serves the web experience, while FastAPI provides the API and domain modules. PostgreSQL stores transactional data, pgvector supports embeddings, and PostGIS supports location search.

## Repository boundaries

- `frontend/` contains the Next.js App Router application.
- `backend/app/api/` contains HTTP routes and request dependencies. `backend/app/core/` owns configuration and logging; `backend/app/db/` owns the SQLAlchemy engine, sessions, and declarative base.
- `backend/app/modules/` contains domain models, schemas, and repositories for catalogue, merchants, locations, materials, recommendations, and search. Cross-domain ORM models share the single `Base`.
- `backend/alembic/` contains the existing migration chain; migration paths and revision identifiers remain stable.
- `backend/tests/` contains backend unit tests and opt-in database integration tests.
- `ai/` remains independent of FastAPI application code. Model implementations are not imported directly into request handlers.
- `infrastructure/` and `docs/` contain deployment configuration and technical documentation. Operational scripts and worker packages are not scaffolded until concrete workflows require them.

## Fashion catalogue

- `products` stores shared identity, description, brand, images, a category reference, and extensible JSON attributes. `product_categories` is a parent/child taxonomy; `attributes_schema` describes category-specific fields without creating category-specific product tables. The legacy product category string is retained for compatibility.
- `product_listings` associates a product with a merchant, price in minor currency units, currency, availability, and product URL. A listing may reference a physical `merchant_locations` branch; a null location remains an online/unspecified listing.
- `merchants` represents a retailer or seller and can remain online-only. `merchant_locations` stores independent branches, address, city/town, state, country, contact details, coordinates, and a PostGIS geography point. Existing merchant location data is migrated to a branch.
- `materials` stores normalized names. `material_claims` retains independent, source-backed evidence records including component, known percentage, evidence type, confidence, raw text, optional source URL, verification status, and retrieval time. Manufacturer specifications, retailer descriptions, label OCR, merchant submissions, and manual verification are supported. Conflicting claims are never overwritten. AI guesses cannot be verified.

## Nearby discovery

`GET /api/v1/discovery/nearby/stores` searches branches, including branches without listings; `GET /api/v1/discovery/nearby` searches branch-linked product listings. Both support either a GPS coordinate pair or a city/town query. GPS searches use PostGIS geography filtering and distance calculations with a fixed 15 km radius; the radius is not client-configurable. City/town searches use the supplied locality and do not treat an address as a precise coordinate or return a fabricated distance. Results include distance only when GPS was used.

The initial ranking orders by product text relevance, availability, distance when available, then currency and price. Price remains denominated by listing currency; a future ranking service must normalize or compare currencies explicitly before treating prices as directly comparable. GPS input is request-scoped; the API does not track users continuously.

## Recommendations

`product_recommendations` stores typed product relationships, optional scores, source, and rationale. Initial types include `similar`, `alternative`, and `complementary`; the type is extensible. The product recommendation API stores and reads these records but does not generate recommendations or invent AI scores. AI model and ranking implementations belong behind interfaces outside `backend/app`.

## Catalogue API

The versioned REST API lives under `/api/v1`. Product, category, merchant, and listing collections use bounded pagination. Categories and merchant branches are managed independently. Product detail responses include images and merchant listings. Material endpoints are read-only and expose source-backed claims without promoting unverified or AI-generated guesses to verified facts.
