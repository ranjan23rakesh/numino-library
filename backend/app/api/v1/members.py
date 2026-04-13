from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.models.loan import LoanStatus
from app.models.member import MemberStatus
from app.schemas.common import Page
from app.schemas.loan import LoanRead
from app.schemas.member import MemberCreate, MemberRead, MemberUpdate
from app.services import loan_service, member_service

router = APIRouter()


@router.post("", response_model=MemberRead, status_code=status.HTTP_201_CREATED)
def create_member(payload: MemberCreate, db: Session = Depends(get_db)) -> MemberRead:
    member = member_service.create_member(db, payload)
    return MemberRead.model_validate(member)


@router.get("", response_model=Page[MemberRead])
def list_members(
    q: str | None = Query(default=None, description="Search in name, email"),
    status_filter: MemberStatus | None = Query(default=None, alias="status"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> Page[MemberRead]:
    items, total = member_service.list_members(
        db, q=q, status=status_filter, limit=limit, offset=offset
    )
    return Page[MemberRead](
        items=[MemberRead.model_validate(m) for m in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{member_id}", response_model=MemberRead)
def get_member(member_id: int, db: Session = Depends(get_db)) -> MemberRead:
    return MemberRead.model_validate(member_service.get_member(db, member_id))


@router.patch("/{member_id}", response_model=MemberRead)
def update_member(
    member_id: int, payload: MemberUpdate, db: Session = Depends(get_db)
) -> MemberRead:
    member = member_service.update_member(db, member_id, payload)
    return MemberRead.model_validate(member)


@router.get("/{member_id}/loans", response_model=Page[LoanRead])
def list_member_loans(
    member_id: int,
    status_filter: LoanStatus | None = Query(default=None, alias="status"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> Page[LoanRead]:
    # Ensure the member exists (404 if not)
    member_service.get_member(db, member_id)
    items, total = loan_service.list_loans(
        db, member_id=member_id, status=status_filter, limit=limit, offset=offset
    )
    return Page[LoanRead](
        items=[LoanRead.model_validate(loan) for loan in items],
        total=total,
        limit=limit,
        offset=offset,
    )
