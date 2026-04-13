from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, computed_field

from app.models.loan import LoanStatus
from app.schemas.book import BookRead
from app.schemas.member import MemberRead


class LoanCreate(BaseModel):
    book_id: int = Field(..., ge=1)
    member_id: int = Field(..., ge=1)
    due_at: datetime | None = None


class LoanRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    book_id: int
    member_id: int
    borrowed_at: datetime
    due_at: datetime
    returned_at: datetime | None
    status: LoanStatus
    created_at: datetime

    @computed_field  # type: ignore[misc]
    @property
    def is_overdue(self) -> bool:
        if self.status == LoanStatus.RETURNED:
            return False
        now = datetime.now(timezone.utc)
        return self.due_at < now


class LoanReadDetailed(LoanRead):
    book: BookRead | None = None
    member: MemberRead | None = None
