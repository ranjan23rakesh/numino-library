import logging

from sqlalchemy import func, or_, select
from app.services.utils import escape_like
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import BookHasActiveLoansError, DuplicateError, NotFoundError
from app.models.book import Book
from app.models.loan import Loan, LoanStatus
from app.schemas.book import BookCreate, BookUpdate

logger = logging.getLogger(__name__)


def create_book(db: Session, payload: BookCreate) -> Book:
    book = Book(
        title=payload.title,
        author=payload.author,
        isbn=payload.isbn,
        published_year=payload.published_year,
        total_copies=payload.total_copies,
        available_copies=payload.total_copies,
    )
    db.add(book)
    try:
        db.commit()
    except IntegrityError as e:
        db.rollback()
        logger.warning("Duplicate ISBN on book create: %s", payload.isbn)
        raise DuplicateError("A book with this ISBN already exists") from e
    db.refresh(book)
    logger.info("Created book id=%d title=%r", book.id, book.title)
    return book


def get_book(db: Session, book_id: int) -> Book:
    book = db.get(Book, book_id)
    if book is None:
        logger.warning("Book %d not found", book_id)
        raise NotFoundError(f"Book {book_id} not found")
    return book


def list_books(
    db: Session,
    q: str | None = None,
    author: str | None = None,
    available_only: bool = False,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[Book], int]:
    stmt = select(Book)
    count_stmt = select(func.count()).select_from(Book)

    if q:
        like = f"%{escape_like(q)}%"
        clause = or_(
            Book.title.ilike(like, escape="\\"),
            Book.author.ilike(like, escape="\\"),
            Book.isbn.ilike(like, escape="\\"),
        )
        stmt = stmt.where(clause)
        count_stmt = count_stmt.where(clause)
    if author:
        like = f"%{escape_like(author)}%"
        stmt = stmt.where(Book.author.ilike(like, escape="\\"))
        count_stmt = count_stmt.where(Book.author.ilike(like, escape="\\"))
    if available_only:
        stmt = stmt.where(Book.available_copies > 0)
        count_stmt = count_stmt.where(Book.available_copies > 0)

    total = db.scalar(count_stmt) or 0
    stmt = stmt.order_by(Book.id.desc()).limit(limit).offset(offset)
    items = list(db.scalars(stmt).all())
    return items, total


def update_book(db: Session, book_id: int, payload: BookUpdate) -> Book:
    book = get_book(db, book_id)
    data = payload.model_dump(exclude_unset=True)

    if "total_copies" in data:
        new_total = data["total_copies"]
        loaned_out = book.total_copies - book.available_copies
        if new_total < loaned_out:
            raise BookHasActiveLoansError(
                f"Cannot set total_copies below {loaned_out}: that many copies are currently on loan"
            )
        book.available_copies = new_total - loaned_out
        book.total_copies = new_total
        data.pop("total_copies")

    for field, value in data.items():
        setattr(book, field, value)

    try:
        db.commit()
    except IntegrityError as e:
        db.rollback()
        logger.warning("Duplicate ISBN on book update: book_id=%d", book_id)
        raise DuplicateError("A book with this ISBN already exists") from e
    db.refresh(book)
    logger.info("Updated book id=%d", book.id)
    return book


def delete_book(db: Session, book_id: int) -> None:
    book = get_book(db, book_id)
    active_loans = db.scalar(
        select(func.count())
        .select_from(Loan)
        .where(Loan.book_id == book_id, Loan.status == LoanStatus.ACTIVE)
    )
    if active_loans:
        raise BookHasActiveLoansError(
            f"Cannot delete book {book_id}: {active_loans} active loan(s) exist"
        )
    db.delete(book)
    db.commit()
    logger.info("Deleted book id=%d", book_id)
