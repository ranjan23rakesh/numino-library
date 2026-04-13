"""Initial schema: books, members, loans, enums, citext

Revision ID: 0001
Revises:
Create Date: 2026-04-11 00:00:00

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS citext")

    member_status = postgresql.ENUM(
        "active", "suspended", "inactive", name="member_status", create_type=False
    )
    loan_status = postgresql.ENUM(
        "active", "returned", name="loan_status", create_type=False
    )
    member_status.create(op.get_bind(), checkfirst=True)
    loan_status.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "books",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("author", sa.Text(), nullable=False),
        sa.Column("isbn", sa.String(length=20), nullable=True),
        sa.Column("published_year", sa.SmallInteger(), nullable=True),
        sa.Column("total_copies", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("available_copies", sa.Integer(), nullable=False, server_default="1"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint("total_copies >= 0", name="ck_books_total_copies_nonneg"),
        sa.CheckConstraint(
            "available_copies >= 0 AND available_copies <= total_copies",
            name="ck_books_available_copies_valid",
        ),
        sa.UniqueConstraint("isbn", name="uq_books_isbn"),
    )
    op.create_index("idx_books_title", "books", ["title"])
    op.create_index("idx_books_author", "books", ["author"])

    op.create_table(
        "members",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column(
            "email",
            postgresql.CITEXT(),
            nullable=False,
        ),
        sa.Column("phone", sa.String(length=32), nullable=True),
        sa.Column(
            "membership_date",
            sa.Date(),
            nullable=False,
            server_default=sa.func.current_date(),
        ),
        sa.Column(
            "status",
            postgresql.ENUM(
                "active", "suspended", "inactive", name="member_status", create_type=False
            ),
            nullable=False,
            server_default="active",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.UniqueConstraint("email", name="uq_members_email"),
    )

    op.create_table(
        "loans",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("book_id", sa.BigInteger(), nullable=False),
        sa.Column("member_id", sa.BigInteger(), nullable=False),
        sa.Column(
            "borrowed_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("returned_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "status",
            postgresql.ENUM("active", "returned", name="loan_status", create_type=False),
            nullable=False,
            server_default="active",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(
            ["book_id"], ["books.id"], ondelete="RESTRICT", name="fk_loans_book_id"
        ),
        sa.ForeignKeyConstraint(
            ["member_id"], ["members.id"], ondelete="RESTRICT", name="fk_loans_member_id"
        ),
        sa.CheckConstraint(
            "returned_at IS NULL OR returned_at >= borrowed_at",
            name="ck_loans_return_after_borrow",
        ),
    )
    op.create_index("idx_loans_member_status", "loans", ["member_id", "status"])
    op.create_index("idx_loans_book_status", "loans", ["book_id", "status"])
    op.create_index(
        "idx_loans_due_at_active",
        "loans",
        ["due_at"],
        postgresql_where=sa.text("returned_at IS NULL"),
    )


def downgrade() -> None:
    op.drop_index("idx_loans_due_at_active", table_name="loans")
    op.drop_index("idx_loans_book_status", table_name="loans")
    op.drop_index("idx_loans_member_status", table_name="loans")
    op.drop_table("loans")
    op.drop_table("members")
    op.drop_index("idx_books_author", table_name="books")
    op.drop_index("idx_books_title", table_name="books")
    op.drop_table("books")
    op.execute("DROP TYPE IF EXISTS loan_status")
    op.execute("DROP TYPE IF EXISTS member_status")
