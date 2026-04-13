from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.member import MemberStatus


class MemberBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=32)


class MemberCreate(MemberBase):
    status: MemberStatus = MemberStatus.ACTIVE


class MemberUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=32)
    status: MemberStatus | None = None


class MemberRead(MemberBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: MemberStatus
    membership_date: date
    created_at: datetime
    updated_at: datetime
