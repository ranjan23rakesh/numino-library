import logging

from sqlalchemy import func, or_, select
from app.services.utils import escape_like
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import DuplicateError, NotFoundError
from app.models.member import Member, MemberStatus
from app.schemas.member import MemberCreate, MemberUpdate

logger = logging.getLogger(__name__)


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
        logger.warning("Duplicate email on member create: %s", payload.email)
        raise DuplicateError("A member with this email already exists") from e
    db.refresh(member)
    logger.info("Created member id=%d name=%r", member.id, member.name)
    return member


def get_member(db: Session, member_id: int) -> Member:
    member = db.get(Member, member_id)
    if member is None:
        logger.warning("Member %d not found", member_id)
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
        like = f"%{escape_like(q)}%"
        clause = or_(
            Member.name.ilike(like, escape="\\"),
            Member.email.ilike(like, escape="\\"),
        )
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
        logger.warning("Duplicate email on member update: member_id=%d", member_id)
        raise DuplicateError("A member with this email already exists") from e
    db.refresh(member)
    logger.info("Updated member id=%d", member.id)
    return member
