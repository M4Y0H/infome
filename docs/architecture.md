# Initial Architecture

Infome starts as a modular monolith in a monorepo. Next.js serves the web experience, while FastAPI provides the API and domain modules. PostgreSQL stores transactional data, pgvector supports embeddings, and PostGIS supports location search.

AI implementations live in `ai/` and must not be imported directly into core FastAPI request handlers. Data ingestion lives in `data-ingestion/`, Redis provides queues/cache, and Celery will run background jobs.

Fabric information is modeled as a source-backed claim. It is prohibited to estimate composition or percentages from photographs alone.
