from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class BookBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=500)
    author: str = Field(..., min_length=1, max_length=300)
    isbn: str | None = Field(default=None, max_length=20)
    published_year: int | None = Field(default=None, ge=1400, le=2100)
    total_copies: int = Field(default=1, ge=0)

    @field_validator("isbn")
    @classmethod
    def _normalize_isbn(cls, v: str | None) -> str | None:
        if v is None:
            return None
        cleaned = v.replace("-", "").replace(" ", "").strip()
        return cleaned or None


class BookCreate(BookBase):
    pass


class BookUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=500)
    author: str | None = Field(default=None, min_length=1, max_length=300)
    isbn: str | None = Field(default=None, max_length=20)
    published_year: int | None = Field(default=None, ge=1400, le=2100)
    total_copies: int | None = Field(default=None, ge=0)


class BookRead(BookBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    available_copies: int
    created_at: datetime
    updated_at: datetime
