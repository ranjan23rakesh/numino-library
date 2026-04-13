from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.models.loan import LoanStatus
from app.schemas.common import Page
from app.schemas.loan import LoanCreate, LoanRead, LoanReadDetailed
from app.services import loan_service

router = APIRouter()


@router.post("", response_model=LoanReadDetailed, status_code=status.HTTP_201_CREATED)
def borrow_book(payload: LoanCreate, db: Session = Depends(get_db)) -> LoanReadDetailed:
    loan = loan_service.borrow_book(db, payload)
    loan = loan_service.get_loan(db, loan.id, with_relations=True)
    return LoanReadDetailed.model_validate(loan)


@router.get("", response_model=Page[LoanReadDetailed])
def list_loans(
    member_id: int | None = None,
    book_id: int | None = None,
    status_filter: LoanStatus | None = Query(default=None, alias="status"),
    overdue: bool = False,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> Page[LoanReadDetailed]:
    items, total = loan_service.list_loans(
        db,
        member_id=member_id,
        book_id=book_id,
        status=status_filter,
        overdue=overdue,
        limit=limit,
        offset=offset,
        with_relations=True,
    )
    return Page[LoanReadDetailed](
        items=[LoanReadDetailed.model_validate(loan) for loan in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{loan_id}", response_model=LoanReadDetailed)
def get_loan(loan_id: int, db: Session = Depends(get_db)) -> LoanReadDetailed:
    loan = loan_service.get_loan(db, loan_id, with_relations=True)
    return LoanReadDetailed.model_validate(loan)


@router.patch("/{loan_id}/return", response_model=LoanReadDetailed)
def return_loan(loan_id: int, db: Session = Depends(get_db)) -> LoanReadDetailed:
    loan_service.return_loan(db, loan_id)
    loan = loan_service.get_loan(db, loan_id, with_relations=True)
    return LoanReadDetailed.model_validate(loan)
