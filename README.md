# Infome

Infome is an AI-powered fashion discovery and intelligence platform for finding clothing, footwear, bags, watches, jewellery, accessories, fragrances, and other fashion products across online retailers and physical stores.

## Stack

- Next.js, React, TypeScript, and Tailwind CSS
- FastAPI, Pydantic, SQLAlchemy, and Alembic
- PostgreSQL with pgvector and PostGIS
- Redis and Celery
- Docker Compose

## Repository layout

- `frontend/`: Next.js web application
- `backend/app/api/`: FastAPI routes and request dependencies
- `backend/app/core/`: configuration and logging
- `backend/app/db/`: database engine, sessions, and declarative base
- `backend/app/modules/`: catalogue, merchants, locations, materials, recommendations, and search
- `backend/alembic/`: database migrations
- `backend/tests/`: backend unit and integration tests
- `ai/`: independent AI model implementations and interfaces
- `infrastructure/`: database and deployment configuration
- `docs/`: architecture and operational documentation

The catalogue uses a hierarchical product taxonomy and extensible attributes, supports evidence-backed material intelligence, and models physical merchant branches separately from online merchants. See [docs/architecture.md](docs/architecture.md) for nearby discovery and recommendation foundations.

## Development

1. Copy the environment template:

   ```powershell
   Copy-Item .env.example .env
   ```

2. Start the infrastructure:

   ```powershell
   docker compose up --build
   ```

3. Run the backend locally:

   ```powershell
   cd backend
   python -m pip install -r requirements.txt
   python -m uvicorn app.main:app --reload
   ```

4. Run the frontend once Node.js is available:

   ```powershell
   cd frontend
   npm install
   npm run dev
   ```

The frontend is available at `http://localhost:3000` and the API health check at `http://localhost:8000/health`.

## Database migrations

From `backend/`:

```powershell
python -m alembic upgrade head
```

## Fabric data policy

Fabric composition and percentages must come from a documented product source and retain a source URL and verification status. Never fabricate material facts from images.

