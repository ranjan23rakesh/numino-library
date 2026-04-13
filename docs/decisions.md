# Design Decisions & Trade-offs

Short notes on the non-obvious choices and what they cost.

## REST, not gRPC

The spec allows either. REST with FastAPI's auto-generated OpenAPI docs is a better fit here:

- The frontend is a browser React app. gRPC-Web would need a proxy (Envoy / grpcwebproxy), adding another container and a codegen step.
- `/docs` (Swagger UI) is an instant reviewer tool — click, poke, see results.
- Pydantic already gives us the schema validation and response modelling gRPC would need `.proto` files for.

gRPC would shine if the client were another backend service or we needed streaming. Neither applies here.

## FastAPI (sync SQLAlchemy)

FastAPI gives us routing, Pydantic validation, dependency injection, and auto docs in a handful of lines.

SQLAlchemy is used **synchronously**, not async, even though FastAPI supports async. Reasons:

- Async SQLAlchemy doubles the complexity of sessions (`AsyncSession`), fixtures, test DB setup, and Alembic's `env.py`. For a CRUD API at this scale the wins are microbenchmarks only.
- Sync code is easier for a reviewer to skim. Services look like plain SQLAlchemy.
- FastAPI happily runs sync endpoints on its thread pool.

## Counters on `books`, not a `book_copies` table

A separate `book_copies` row-per-physical-copy table is strictly more correct: you could track per-copy condition, barcode, loan history. But:

- It roughly doubles the model complexity.
- The spec asks for basic book tracking, not per-copy lifecycle.
- The borrow/return flow still needs the same transactional lock.

Counters (`total_copies`, `available_copies`) with a `CHECK` constraint and `SELECT ... FOR UPDATE` on borrow/return give the same correctness for the feature set we care about.

Trade-off: no per-copy history. Upgrading later is a migration, not a rewrite — existing loans can be backfilled against synthetic copy rows.

## Transactional borrow/return with `SELECT FOR UPDATE`

`available_copies` is a mutable counter. Two concurrent borrow calls can both read `available_copies = 1` and both succeed, leaving the counter at -1.

Both `loan_service.borrow_book` and `loan_service.return_loan` load the `books` row with `.with_for_update()` inside a transaction. Concurrent borrowers block on the row lock until the first commits, then re-read the counter and either succeed or get a 409.

Alternative: atomic `UPDATE books SET available_copies = available_copies - 1 WHERE id = :id AND available_copies > 0 RETURNING ...` (zero locks, single round-trip). Slightly faster but harder to read. Row lock was chosen for clarity.

## Overdue is computed, not persisted

Two options:

1. **Store** `status = 'overdue'` and flip it via a scheduled job.
2. **Compute** at query/response time: a loan is overdue if `status = 'active' AND due_at < now()`.

Option 2 wins:

- No cron. No drift between job runs. Always accurate.
- A partial index on `(due_at) WHERE returned_at IS NULL` makes the query cheap.
- `LoanRead.is_overdue` is a Pydantic `@computed_field` — the frontend doesn't need to know the rule.

Trade-off: "time a loan became overdue" isn't queryable. If the app needed reporting on state transitions, we'd persist it.

## Email as `CITEXT`

`example@foo.com` and `Example@Foo.com` are the same user. Doing it properly means either:
- Normalizing on write (fragile), or
- Using Postgres's `citext` type (one line, lets the database enforce it).

We went with `citext`. The migration runs `CREATE EXTENSION IF NOT EXISTS citext`. Note: on managed Postgres you may need a DBA to enable the extension; the stock Docker image has it available to the `postgres` superuser by default.

## Enum types in Postgres

Native Postgres enums (`member_status`, `loan_status`) rather than `VARCHAR + CHECK`. They're self-documenting in `psql` and prevent bad values at the database layer. The downside is that `ALTER TYPE` is painful, so all enum values are declared up front in migration `0001`.

## Pydantic DTOs separate from ORM models

Three layers: SQLAlchemy models (storage), Pydantic schemas (API shape), service functions (business logic). It's a little extra code for a small app, but it means:

- Response shape can drift from the storage shape without churning the DB.
- Validation errors come back as clean 422s without touching the ORM.
- Each layer has one job.

## Services, no repository layer

Services talk to SQLAlchemy directly. No separate `repository/` abstraction. At this scale repositories would add ceremony without solving a real problem. If the project grew and we started needing to mock the data layer in isolation, that's when to split them.

## Domain errors as custom exceptions

`BookUnavailableError`, `MemberInactiveError`, `LoanAlreadyReturnedError`, etc. — all subclasses of `DomainError` with a `code` and `status_code`. A single FastAPI exception handler converts them to `{"detail": {"code": "...", "message": "..."}}` with HTTP 409.

The alternative was raising `HTTPException` directly in service code, but that couples business logic to HTTP semantics. Pure exceptions keep the services testable without a request context.

## Integration-style tests against real Postgres

`tests/conftest.py` creates a `library_test` database on the same Postgres instance, builds the schema from `Base.metadata`, and wraps each test in a transaction that gets rolled back.

Why not SQLite in memory? We use `citext` and Postgres enums — SQLite would lie about both. Running tests against the real database means the test suite also exercises migrations and type quirks that would otherwise only surface in production.

## Frontend: hand-rolled Tailwind, not a component library

Tailwind CSS plus a small handful of reusable primitives in `frontend/src/components/ui/` (Button, Input, Select, Modal, Table, Badge, empty/loading states).

shadcn/ui would look more polished but needs an interactive `init`. For a take-home the custom primitives are fine — they're ~150 lines total and match the app's simple shape. If the project grew, swapping in shadcn would touch only those primitive files.

## TanStack Query, not raw `fetch + useEffect`

One small reason: caching and invalidation. The dashboard, books page, and borrow dialog all read from overlapping data. TanStack Query handles cache keying, staleness, and invalidation on mutation — which means "return a loan" correctly refreshes the loans list *and* the book's `available_copies` on the books page without a page reload.

## Env vars in one place

A single `.env.example` at the repo root. Compose reads it; the backend and frontend each inherit the variables they need. Multiple env files were considered and rejected — one source of truth is simpler for reviewers.
