# Database Schema

Three tables, normalized, with foreign keys enforced and indexes sized for the queries the app actually runs.

## ERD

```
┌─────────────────────┐         ┌─────────────────────┐         ┌─────────────────────┐
│       books         │         │        loans        │         │       members       │
├─────────────────────┤         ├─────────────────────┤         ├─────────────────────┤
│ id           PK     │◄────────│ book_id      FK     │────────►│ id           PK     │
│ title               │         │ member_id    FK     │         │ name                │
│ author              │         │ borrowed_at         │         │ email   (citext, U) │
│ isbn         (U)    │         │ due_at              │         │ phone               │
│ published_year      │         │ returned_at (null)  │         │ membership_date     │
│ total_copies        │         │ status  (enum)      │         │ status  (enum)      │
│ available_copies    │         │ created_at          │         │ created_at          │
│ created_at          │         └─────────────────────┘         │ updated_at          │
│ updated_at          │                                         └─────────────────────┘
└─────────────────────┘
```

## `books`

| Column | Type | Notes |
|---|---|---|
| `id` | `BIGSERIAL` PK | |
| `title` | `TEXT NOT NULL` | |
| `author` | `TEXT NOT NULL` | |
| `isbn` | `VARCHAR(20)` | Unique (nullable) |
| `published_year` | `SMALLINT` | Nullable |
| `total_copies` | `INTEGER NOT NULL DEFAULT 1` | `CHECK (>= 0)` |
| `available_copies` | `INTEGER NOT NULL DEFAULT 1` | `CHECK (>= 0 AND <= total_copies)` |
| `created_at` / `updated_at` | `TIMESTAMPTZ NOT NULL` | Via `TimestampMixin`, `onupdate=func.now()` |

**Indexes**
- `idx_books_title` on `(title)` — supports search
- `idx_books_author` on `(author)` — supports filtering
- `uq_books_isbn` unique on `(isbn)`

## `members`

| Column | Type | Notes |
|---|---|---|
| `id` | `BIGSERIAL` PK | |
| `name` | `TEXT NOT NULL` | |
| `email` | `CITEXT NOT NULL` | Unique, case-insensitive (requires `citext` extension) |
| `phone` | `VARCHAR(32)` | Nullable |
| `membership_date` | `DATE NOT NULL DEFAULT CURRENT_DATE` | |
| `status` | `member_status NOT NULL DEFAULT 'active'` | Enum: `active`, `suspended`, `inactive` |
| `created_at` / `updated_at` | `TIMESTAMPTZ NOT NULL` | |

**Indexes**
- `uq_members_email` unique on `(email)`

## `loans`

| Column | Type | Notes |
|---|---|---|
| `id` | `BIGSERIAL` PK | |
| `book_id` | `BIGINT NOT NULL` | FK → `books(id)` `ON DELETE RESTRICT` |
| `member_id` | `BIGINT NOT NULL` | FK → `members(id)` `ON DELETE RESTRICT` |
| `borrowed_at` | `TIMESTAMPTZ NOT NULL DEFAULT now()` | |
| `due_at` | `TIMESTAMPTZ NOT NULL` | Default `borrowed_at + LOAN_PERIOD_DAYS` (14, env-configurable) |
| `returned_at` | `TIMESTAMPTZ NULL` | NULL while the loan is active |
| `status` | `loan_status NOT NULL DEFAULT 'active'` | Enum: `active`, `returned` |
| `created_at` | `TIMESTAMPTZ NOT NULL DEFAULT now()` | |

**Constraints**
- `ck_loans_return_after_borrow` — `returned_at IS NULL OR returned_at >= borrowed_at`

**Indexes**
- `idx_loans_member_status` on `(member_id, status)` — "books a member has out"
- `idx_loans_book_status` on `(book_id, status)` — "who has this book?"
- `idx_loans_due_at_active` partial on `(due_at) WHERE returned_at IS NULL` — fast overdue lookups

## Enums

- `member_status`: `active`, `suspended`, `inactive`
- `loan_status`: `active`, `returned`

Both are native Postgres enums created once in migration `0001`. All values are defined up front to avoid the pain of `ALTER TYPE` down the line.

## Extensions

- `citext` — case-insensitive text type, used for `members.email`. The migration runs `CREATE EXTENSION IF NOT EXISTS citext`.

## Overdue semantics

A loan is considered overdue when `status = 'active' AND due_at < now()`. This is computed at query time (as a filter) and at response time (as the `is_overdue` boolean on `LoanRead`). It is not stored. See [decisions.md](decisions.md) for the reasoning.
