from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import DuplicateError, NotFoundError
from app.models.member import Member, MemberStatus
from app.schemas.member import MemberCreate, MemberUpdate


def create_member(db: Session, payload: MemberCreate) -> Member:
    member = Member(
        name=payload.name,
        email=payload.email,
        phone=payload.phone,
        status=payload.status,
    )
    db.add(member)
    try:
        db.commit()
    except IntegrityError as e:
        db.rollback()
        raise DuplicateError("A member with this email already exists") from e
    db.refresh(member)
    return member


def get_member(db: Session, member_id: int) -> Member:
    member = db.get(Member, member_id)
    if member is None:
        raise NotFoundError(f"Member {member_id} not found")
    return member


def list_members(
    db: Session,
    q: str | None = None,
    status: MemberStatus | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[Member], int]:
    stmt = select(Member)
    count_stmt = select(func.count()).select_from(Member)

    if q:
        like = f"%{q}%"
        clause = or_(Member.name.ilike(like), Member.email.ilike(like))
        stmt = stmt.where(clause)
        count_stmt = count_stmt.where(clause)
    if status is not None:
        stmt = stmt.where(Member.status == status)
        count_stmt = count_stmt.where(Member.status == status)

    total = db.scalar(count_stmt) or 0
    stmt = stmt.order_by(Member.id.desc()).limit(limit).offset(offset)
    items = list(db.scalars(stmt).all())
    return items, total


def update_member(db: Session, member_id: int, payload: MemberUpdate) -> Member:
    member = get_member(db, member_id)
    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(member, field, value)
    try:
        db.commit()
    except IntegrityError as e:
        db.rollback()
        raise DuplicateError("A member with this email already exists") from e
    db.refresh(member)
    return member
