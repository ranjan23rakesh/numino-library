import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import settings
from app.core.exceptions import (
    BookUnavailableError,
    LoanAlreadyReturnedError,
    MemberInactiveError,
    NotFoundError,
)
from app.models.book import Book
from app.models.loan import Loan, LoanStatus
from app.models.member import Member, MemberStatus
from app.schemas.loan import LoanCreate

logger = logging.getLogger(__name__)


def borrow_book(db: Session, payload: LoanCreate) -> Loan:
    """Atomically borrow a book for a member.

    Locks the book row for update to prevent concurrent borrowers from
    driving available_copies below zero.
    """
    book = db.execute(
        select(Book).where(Book.id == payload.book_id).with_for_update()
    ).scalar_one_or_none()
    if book is None:
        raise NotFoundError(f"Book {payload.book_id} not found")

    member = db.execute(
        select(Member).where(Member.id == payload.member_id).with_for_update()
    ).scalar_one_or_none()
    if member is None:
        raise NotFoundError(f"Member {payload.member_id} not found")

    if member.status != MemberStatus.ACTIVE:
        logger.warning("Borrow rejected: member %d is %s", member.id, member.status.value)
        raise MemberInactiveError(
            f"Member {member.id} is {member.status.value} and cannot borrow books"
        )

    if book.available_copies <= 0:
        logger.warning("Borrow rejected: book %d has no available copies", book.id)
        raise BookUnavailableError(f"Book {book.id} has no available copies")

    now = datetime.now(timezone.utc)
    due_at = payload.due_at or now + timedelta(days=settings.LOAN_PERIOD_DAYS)

    book.available_copies -= 1

    loan = Loan(
        book_id=book.id,
        member_id=member.id,
        borrowed_at=now,
        due_at=due_at,
        status=LoanStatus.ACTIVE,
    )
    db.add(loan)
    db.commit()
    db.refresh(loan)
    logger.info("Loan created: id=%d book=%d member=%d due=%s", loan.id, book.id, member.id, due_at)
    return loan


def return_loan(db: Session, loan_id: int) -> Loan:
    """Atomically return a borrowed book.

    Locks both the loan and its book row so a concurrent caller cannot
    double-return.
    """
    loan = db.execute(
        select(Loan).where(Loan.id == loan_id).with_for_update()
    ).scalar_one_or_none()
    if loan is None:
        raise NotFoundError(f"Loan {loan_id} not found")

    if loan.status == LoanStatus.RETURNED:
        logger.warning("Return rejected: loan %d already returned", loan_id)
        raise LoanAlreadyReturnedError(f"Loan {loan_id} was already returned")

    book = db.execute(
        select(Book).where(Book.id == loan.book_id).with_for_update()
    ).scalar_one()

    loan.status = LoanStatus.RETURNED
    loan.returned_at = datetime.now(timezone.utc)
    book.available_copies = min(book.available_copies + 1, book.total_copies)

    db.commit()
    db.refresh(loan)
    logger.info("Loan returned: id=%d book=%d", loan_id, loan.book_id)
    return loan


def get_loan(db: Session, loan_id: int, *, with_relations: bool = False) -> Loan:
    stmt = select(Loan).where(Loan.id == loan_id)
    if with_relations:
        stmt = stmt.options(selectinload(Loan.book), selectinload(Loan.member))
    loan = db.scalars(stmt).one_or_none()
    if loan is None:
        raise NotFoundError(f"Loan {loan_id} not found")
    return loan


def list_loans(
    db: Session,
    *,
    member_id: int | None = None,
    book_id: int | None = None,
    status: LoanStatus | None = None,
    overdue: bool = False,
    limit: int = 20,
    offset: int = 0,
    with_relations: bool = False,
) -> tuple[list[Loan], int]:
    stmt = select(Loan)
    count_stmt = select(func.count()).select_from(Loan)

    if member_id is not None:
        stmt = stmt.where(Loan.member_id == member_id)
        count_stmt = count_stmt.where(Loan.member_id == member_id)
    if book_id is not None:
        stmt = stmt.where(Loan.book_id == book_id)
        count_stmt = count_stmt.where(Loan.book_id == book_id)
    if status is not None:
        stmt = stmt.where(Loan.status == status)
        count_stmt = count_stmt.where(Loan.status == status)
    if overdue:
        now = datetime.now(timezone.utc)
        stmt = stmt.where(Loan.status == LoanStatus.ACTIVE, Loan.due_at < now)
        count_stmt = count_stmt.where(Loan.status == LoanStatus.ACTIVE, Loan.due_at < now)

    total = db.scalar(count_stmt) or 0

    if with_relations:
        stmt = stmt.options(selectinload(Loan.book), selectinload(Loan.member))

    stmt = stmt.order_by(Loan.id.desc()).limit(limit).offset(offset)
    items = list(db.scalars(stmt).all())
    return items, total
