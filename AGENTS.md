# Infome Engineering Standards

- Use a modular monolith. Keep AI model code outside `backend/app`; expose stable interfaces instead.
- Frontend code uses Next.js App Router, strict TypeScript, React Server Components by default, and Tailwind CSS for UI work.
- Backend code uses FastAPI, Pydantic, SQLAlchemy 2.0, and Alembic. Type hint public functions and data models.
- Use `snake_case` for Python modules/functions and `camelCase` for TypeScript variables/functions.
- Keep secrets in `.env` or deployment secret stores. Never commit real credentials.
- Use structured, contextual logging and return stable API error responses.
- Add or update tests for implemented behavior. Run the smallest relevant test suite first.
- Database migrations must be reversible where practical and must preserve existing data.
- Never infer fabric composition or percentages from a photograph. Material claims require a source URL and explicit verification status.
- Currency values use the smallest currency unit (kobo for NGN) in integer fields.
- Prefer small modules and concrete implementations over speculative abstractions.
