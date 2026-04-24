import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


class DomainError(Exception):
    code: str = "domain_error"
    status_code: int = 409

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class NotFoundError(DomainError):
    code = "not_found"
    status_code = 404


class BookUnavailableError(DomainError):
    code = "book_unavailable"
    status_code = 409


class MemberInactiveError(DomainError):
    code = "member_inactive"
    status_code = 409


class LoanAlreadyReturnedError(DomainError):
    code = "loan_already_returned"
    status_code = 409


class BookHasActiveLoansError(DomainError):
    code = "book_has_active_loans"
    status_code = 409


class DuplicateError(DomainError):
    code = "duplicate"
    status_code = 409


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(DomainError)
    async def _domain_error_handler(_request: Request, exc: DomainError) -> JSONResponse:
        logger.warning("Domain error [%s] %s", exc.code, exc.message)
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": {"code": exc.code, "message": exc.message}},
        )
