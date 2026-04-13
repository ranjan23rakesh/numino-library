from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.book import BookCreate, BookRead, BookUpdate
from app.schemas.common import Page
from app.services import book_service

router = APIRouter()


@router.post("", response_model=BookRead, status_code=status.HTTP_201_CREATED)
def create_book(payload: BookCreate, db: Session = Depends(get_db)) -> BookRead:
    book = book_service.create_book(db, payload)
    return BookRead.model_validate(book)


@router.get("", response_model=Page[BookRead])
def list_books(
    q: str | None = Query(default=None, description="Search in title, author, isbn"),
    author: str | None = None,
    available_only: bool = False,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> Page[BookRead]:
    items, total = book_service.list_books(
        db, q=q, author=author, available_only=available_only, limit=limit, offset=offset
    )
    return Page[BookRead](
        items=[BookRead.model_validate(b) for b in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{book_id}", response_model=BookRead)
def get_book(book_id: int, db: Session = Depends(get_db)) -> BookRead:
    return BookRead.model_validate(book_service.get_book(db, book_id))


@router.patch("/{book_id}", response_model=BookRead)
def update_book(book_id: int, payload: BookUpdate, db: Session = Depends(get_db)) -> BookRead:
    book = book_service.update_book(db, book_id, payload)
    return BookRead.model_validate(book)


@router.delete("/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_book(book_id: int, db: Session = Depends(get_db)) -> None:
    book_service.delete_book(db, book_id)
