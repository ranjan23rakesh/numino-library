from fastapi import APIRouter

from app.api.v1 import books, loans, members

api_router = APIRouter()
api_router.include_router(books.router, prefix="/books", tags=["books"])
api_router.include_router(members.router, prefix="/members", tags=["members"])
api_router.include_router(loans.router, prefix="/loans", tags=["loans"])
