# Initial Architecture

Infome starts as a modular monolith in a monorepo. Next.js serves the web experience, while FastAPI provides the API and domain modules. PostgreSQL stores transactional data, pgvector supports embeddings, and PostGIS supports location search.

AI implementations live in `ai/` and must not be imported directly into core FastAPI request handlers. Data ingestion lives in `data-ingestion/`, Redis provides queues/cache, and Celery will run background jobs.

Fabric information is modeled as a source-backed claim. It is prohibited to estimate composition or percentages from photographs alone.

## Catalogue data model

- `products` stores product-level identity and descriptive fields. Product images are kept in `product_images`.
- `merchants` stores retailer identity and contact/location fields. Each `product_listings` row records one merchant's product URL, price in minor currency units, currency, and availability; prices are not shared across product records.
- `materials` stores normalized names. The original `material_claims` table remains the evidence record and is extended with a material reference, raw evidence, evidence type, confidence, and retrieval time. Existing claims are backfilled to `materials` during migration.
- Claims remain independent rows, so conflicting percentages or sources are retained. AI guesses are marked `ai_guess` and the database rejects claims that mark those guesses as verified.

## Catalogue API

The versioned REST API lives under `/api/v1`. Product and merchant collections use bounded offset pagination with totals. Product listings are managed independently from products, and product detail responses include images and merchant listings. Material endpoints are read-only and expose source-backed claims without promoting unverified or AI-generated guesses to verified facts.
