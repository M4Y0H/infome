# Infome

Infome is an AI-powered clothing discovery platform for finding products across online retailers and physical stores in Nigeria.

## Stack

- Next.js, React, TypeScript, and Tailwind CSS
- FastAPI, Pydantic, SQLAlchemy, and Alembic
- PostgreSQL with pgvector and PostGIS
- Redis and Celery
- Docker Compose

## Repository layout

- `frontend/`: Next.js web application
- `backend/`: FastAPI modular monolith and database migrations
- `ai/`: independent AI model implementations and interfaces
- `data-ingestion/`: retailer and store ingestion jobs
- `infrastructure/`: database and deployment configuration
- `docs/`: architecture and operational documentation
- `tests/`: cross-component tests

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

