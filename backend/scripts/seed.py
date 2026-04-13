"""Seed the database with sample books, members, and loans.

Idempotent: deletes all rows first, then re-inserts.
Run via: `docker compose run --rm backend python -m scripts.seed`
       or `make seed`
"""
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete

from app.core.database import SessionLocal
from app.models.book import Book
from app.models.loan import Loan, LoanStatus
from app.models.member import Member, MemberStatus

SAMPLE_BOOKS = [
    {"title": "The Pragmatic Programmer", "author": "Andrew Hunt, David Thomas",
     "isbn": "9780135957059", "published_year": 2019, "total_copies": 3},
    {"title": "Clean Code", "author": "Robert C. Martin",
     "isbn": "9780132350884", "published_year": 2008, "total_copies": 2},
    {"title": "Designing Data-Intensive Applications", "author": "Martin Kleppmann",
     "isbn": "9781449373320", "published_year": 2017, "total_copies": 2},
    {"title": "The Mythical Man-Month", "author": "Frederick P. Brooks Jr.",
     "isbn": "9780201835953", "published_year": 1995, "total_copies": 1},
    {"title": "Refactoring", "author": "Martin Fowler",
     "isbn": "9780134757599", "published_year": 2018, "total_copies": 2},
    {"title": "Structure and Interpretation of Computer Programs",
     "author": "Harold Abelson, Gerald Jay Sussman", "isbn": "9780262510875",
     "published_year": 1996, "total_copies": 2},
    {"title": "Code Complete", "author": "Steve McConnell",
     "isbn": "9780735619678", "published_year": 2004, "total_copies": 1},
    {"title": "The C Programming Language", "author": "Brian W. Kernighan, Dennis M. Ritchie",
     "isbn": "9780131103627", "published_year": 1988, "total_copies": 2},
    {"title": "Domain-Driven Design", "author": "Eric Evans",
     "isbn": "9780321125217", "published_year": 2003, "total_copies": 1},
    {"title": "Python Crash Course", "author": "Eric Matthes",
     "isbn": "9781593279288", "published_year": 2019, "total_copies": 3},
]

SAMPLE_MEMBERS = [
    {"name": "Alice Johnson", "email": "alice@example.com", "phone": "+1-555-0101"},
    {"name": "Bob Smith", "email": "bob@example.com", "phone": "+1-555-0102"},
    {"name": "Carol Davis", "email": "carol@example.com", "phone": "+1-555-0103"},
    {"name": "David Lee", "email": "david@example.com", "phone": "+1-555-0104"},
    {"name": "Eve Martinez", "email": "eve@example.com", "phone": "+1-555-0105"},
]


def seed() -> None:
    db = SessionLocal()
    try:
        print("Clearing existing data...")
        db.execute(delete(Loan))
        db.execute(delete(Member))
        db.execute(delete(Book))
        db.commit()

        print("Inserting books...")
        books = []
        for data in SAMPLE_BOOKS:
            book = Book(**data, available_copies=data["total_copies"])
            db.add(book)
            books.append(book)

        print("Inserting members...")
        members = []
        for data in SAMPLE_MEMBERS:
            member = Member(**data, status=MemberStatus.ACTIVE)
            db.add(member)
            members.append(member)

        db.flush()

        print("Inserting sample loans...")
        now = datetime.now(timezone.utc)

        # Active loan, not yet due
        loan1 = Loan(
            book_id=books[0].id,
            member_id=members[0].id,
            borrowed_at=now - timedelta(days=3),
            due_at=now + timedelta(days=11),
            status=LoanStatus.ACTIVE,
        )
        books[0].available_copies -= 1

        # Active loan, overdue
        loan2 = Loan(
            book_id=books[1].id,
            member_id=members[1].id,
            borrowed_at=now - timedelta(days=20),
            due_at=now - timedelta(days=6),
            status=LoanStatus.ACTIVE,
        )
        books[1].available_copies -= 1

        # Active loan, due soon
        loan3 = Loan(
            book_id=books[2].id,
            member_id=members[0].id,
            borrowed_at=now - timedelta(days=12),
            due_at=now + timedelta(days=2),
            status=LoanStatus.ACTIVE,
        )
        books[2].available_copies -= 1

        # Returned loan
        loan4 = Loan(
            book_id=books[3].id,
            member_id=members[2].id,
            borrowed_at=now - timedelta(days=30),
            due_at=now - timedelta(days=16),
            returned_at=now - timedelta(days=18),
            status=LoanStatus.RETURNED,
        )

        # Another returned loan
        loan5 = Loan(
            book_id=books[4].id,
            member_id=members[3].id,
            borrowed_at=now - timedelta(days=40),
            due_at=now - timedelta(days=26),
            returned_at=now - timedelta(days=28),
            status=LoanStatus.RETURNED,
        )

        db.add_all([loan1, loan2, loan3, loan4, loan5])
        db.commit()

        print(f"Seeded {len(books)} books, {len(members)} members, 5 loans.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
