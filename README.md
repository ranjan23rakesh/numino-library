# Neighborhood Library Service

A small web app for managing a neighborhood library: books, members, and borrowing / returning operations. Built as a take-home project with a production-flavoured layout.

## Architecture

```
  Next.js 14 (App Router)  ──►  FastAPI (Python)  ──►  PostgreSQL 16
  React, Tailwind, RQ            SQLAlchemy 2.0
     localhost:3000              localhost:8000          localhost:5432
```

All three components run in Docker Compose. One command spins everything up.

## Tech Stack

**Backend**
- Python 3.12, [FastAPI](https://fastapi.tiangolo.com/) for the REST API and auto-generated OpenAPI docs
- SQLAlchemy 2.0 (typed ORM) + Alembic migrations
- Pydantic v2 for request/response validation
- `psycopg` (v3) as the PostgreSQL driver
- `pytest` + `httpx` TestClient for API tests
- `ruff` for lint + format

**Frontend**
- Next.js 14 with the App Router, TypeScript strict mode
- Tailwind CSS + hand-rolled components (tables, modals, forms, badges)
- TanStack Query for data fetching, caching, and mutations
- Typed `fetch` wrapper in [`frontend/src/lib/api.ts`](frontend/src/lib/api.ts)

**Infra**
- Docker Compose (postgres + backend + frontend)
- Postgres 16 with the `citext` extension for case-insensitive emails
- Root [`Makefile`](Makefile) for common commands

## Prerequisites

- Docker Desktop (Windows / macOS) or Docker Engine + Docker Compose v2 plugin (Linux / WSL)
- That's it — Python and Node are only required for non-Docker local dev (see below).

## Quick start

```bash
cp .env.example .env
docker compose up --build
```

Then open:
- Frontend: <http://localhost:3000>
- API docs (Swagger UI): <http://localhost:8000/docs>
- ReDoc: <http://localhost:8000/redoc>
- Health: <http://localhost:8000/health>

The backend container runs `alembic upgrade head` on startup, so the schema is ready before Uvicorn accepts traffic.

### Seed sample data

```bash
make seed
# or
docker compose run --rm backend python -m scripts.seed
```

This inserts 10 books, 5 members, and 5 sample loans (active, overdue, returned).

### Run the end-to-end demo client

```bash
make sample-client
# or
docker compose run --rm backend python -m scripts.sample_client
```

This script hits the running API and performs: create a book → create a member → borrow → list the member's active loans → return → list returned loans → attempt a double-return (expected 409). Useful for a quick sanity check.

### Shut down

```bash
make down          # stop containers
make clean         # stop + remove volumes (destroys Postgres data)
```

## Running tests

```bash
make test-backend
# or
docker compose run --rm backend pytest -v
```

Tests use a dedicated `library_test` database on the same Postgres instance, create the schema from `Base.metadata`, and wrap each test in a transaction that is rolled back afterwards for isolation. Coverage includes:

- Books CRUD (create, read, list + search, update, duplicate ISBN, delete)
- Members CRUD (create, duplicate email, update status, filter by status)
- Loans business rules (happy-path borrow, no copies available, inactive member, happy-path return, double-return, overdue flag + filter, member loans subresource)

## Makefile shortcuts

Run `make help` for the full list. Common ones:

| Command | Purpose |
|---|---|
| `make up` | Start all services (builds if needed) |
| `make down` | Stop all services |
| `make seed` | Load sample data |
| `make sample-client` | Run the end-to-end demo script |
| `make migrate` | Apply pending migrations |
| `make revision m="..."` | Create a new Alembic revision |
| `make test-backend` | Run backend pytest suite |
| `make db-shell` | `psql` into the running database |
| `make backend-shell` | Open a shell in the backend container |

## Local development without Docker

You can run the stack on the host if you'd rather not use containers.

**Backend**
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
# Point DATABASE_URL at a local Postgres you already have running:
export DATABASE_URL=postgresql+psycopg://library:librarypass@localhost:5432/library
alembic upgrade head
uvicorn app.main:app --reload
```

**Frontend**
```bash
cd frontend
npm install
export NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
npm run dev
```

## Database schema

Three tables, kept normalized but deliberately simple. Details and trade-offs are in [`docs/schema.md`](docs/schema.md) and [`docs/decisions.md`](docs/decisions.md).

- **`books`** — `id`, `title`, `author`, `isbn`, `published_year`, `total_copies`, `available_copies`, timestamps. Copy tracking uses counters rather than a separate `book_copies` table.
- **`members`** — `id`, `name`, `email` (`citext`, unique), `phone`, `membership_date`, `status` (enum: `active | suspended | inactive`), timestamps.
- **`loans`** — `id`, `book_id`, `member_id`, `borrowed_at`, `due_at`, `returned_at`, `status` (enum: `active | returned`), `created_at`. Overdue is computed at query/response time rather than persisted.

Indexes support the common queries (books by title/author, loans by member+status, loans by book+status, partial index on `due_at` for active-and-overdue).

## API reference

Full interactive reference: <http://localhost:8000/docs>. Summary:

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/v1/books` | Create a book |
| `GET` | `/api/v1/books` | List books (`q`, `author`, `available_only`, `limit`, `offset`) |
| `GET` | `/api/v1/books/{id}` | Get one |
| `PATCH` | `/api/v1/books/{id}` | Partial update |
| `DELETE` | `/api/v1/books/{id}` | Delete (409 if active loans exist) |
| `POST` | `/api/v1/members` | Create a member |
| `GET` | `/api/v1/members` | List members (`q`, `status`, `limit`, `offset`) |
| `GET` | `/api/v1/members/{id}` | Get one |
| `PATCH` | `/api/v1/members/{id}` | Partial update |
| `GET` | `/api/v1/members/{id}/loans` | List a member's loans (`status=active|returned`) |
| `POST` | `/api/v1/loans` | Borrow a book (`book_id`, `member_id`, optional `due_at`) |
| `GET` | `/api/v1/loans` | List loans (`member_id`, `book_id`, `status`, `overdue`, `limit`, `offset`) |
| `GET` | `/api/v1/loans/{id}` | Get one |
| `PATCH` | `/api/v1/loans/{id}/return` | Mark returned |
| `GET` | `/health`, `/health/ready` | Liveness / readiness |

**Business rules** (enforced in [`backend/app/services/loan_service.py`](backend/app/services/loan_service.py)):
- Borrowing locks the book row `FOR UPDATE` so concurrent borrowers can't oversubscribe the last copy.
- A member must be `active` to borrow.
- Returning an already-returned loan yields 409.
- Due date defaults to `borrowed_at + LOAN_PERIOD_DAYS` (14, configurable via env).
- Loans are flagged overdue dynamically (`status=active AND due_at < now()`).

**Error shape** — domain errors return `{"detail": {"code": "...", "message": "..."}}` with HTTP 409; Pydantic validation errors return the FastAPI default 422 shape.

## Project structure

```
numino_assignment/
├── backend/
│   ├── app/
│   │   ├── api/v1/         # FastAPI routers (books, members, loans)
│   │   ├── core/           # config, database, exception handlers
│   │   ├── models/         # SQLAlchemy ORM models
│   │   ├── schemas/        # Pydantic request/response DTOs
│   │   ├── services/       # business logic, transactions
│   │   └── main.py         # FastAPI app factory
│   ├── alembic/            # migrations
│   ├── scripts/            # seed.py, sample_client.py, entrypoint.sh
│   ├── tests/              # pytest suite
│   ├── pyproject.toml
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── app/            # Next.js App Router pages
│   │   ├── components/     # ui primitives + feature components
│   │   ├── lib/            # api client, providers, formatters
│   │   └── types/          # shared TS types mirroring backend DTOs
│   ├── package.json
│   └── Dockerfile
├── docs/
│   ├── schema.md           # Schema details + ERD
│   └── decisions.md        # Architecture trade-offs
├── docker-compose.yml
├── Makefile
├── .env.example
└── README.md
```

## Known limitations / next steps

- **No authentication.** The spec does not require it; adding staff login (JWT or sessions) would be the natural next step.
- **Copy tracking is by counter, not per-copy.** Good enough for core functionality; a `book_copies` table would enable per-copy condition / barcode tracking.
- **Overdue state is computed, not persisted.** If reporting needed to query historical overdue transitions, a persisted state + scheduled job would be needed.
- **Frontend is pragmatic, not designed.** Hand-rolled Tailwind components instead of a full design system. shadcn/ui or a polished component library would be a next upgrade.
- **No CI.** GitHub Actions running `ruff`, `pytest`, and `npm run lint` would be a small addition.
- **Fines / due date notifications / reservations** are not implemented.

## Troubleshooting

- **Port already in use** — override in `.env` (`BACKEND_PORT=8001`, `FRONTEND_PORT=3001`, `POSTGRES_PORT=55432`).
- **Backend exits with a migration error on fresh start** — run `make clean` to drop the volume, then `make up` to rebuild from scratch.
- **Frontend can't reach the API on WSL2** — make sure `NEXT_PUBLIC_API_URL` in `.env` points to `http://localhost:8000/api/v1` (the browser, not the container network, makes that request).
- **`citext` extension errors** — the migration runs `CREATE EXTENSION IF NOT EXISTS citext`. The default `postgres` superuser in the container has the needed privileges; on managed Postgres you may need to install the extension ahead of time.
