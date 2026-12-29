from flask import current_app, g

from ..extensions import db
from ..repositories import (SqlAlchemyBookRepository, SqlAlchemyLoanRepository,
                            SqlAlchemyMemberRepository)
from .exceptions import BusinessRuleError, LibraryError, NotFoundError, ValidationError
from .library_service import LOAN_STATUSES, LibraryService


def get_library_service() -> LibraryService:
    """Composition root: the one place that decides WHICH repositories are used.

    For every web request the service is wired to the SQLAlchemy (PostgreSQL)
    repositories. Tests build the service with in-memory repositories instead.
    """
    if "library_service" not in g:
        cfg = current_app.config
        g.library_service = LibraryService(
            books=SqlAlchemyBookRepository(db.session),
            members=SqlAlchemyMemberRepository(db.session),
            loans=SqlAlchemyLoanRepository(db.session),
            loan_days=cfg["LOAN_DAYS"],
            max_active_loans=cfg["MAX_ACTIVE_LOANS"],
            fine_per_day=cfg["FINE_PER_DAY"],
        )
    return g.library_service


__all__ = ["LibraryService", "get_library_service", "LOAN_STATUSES", "LibraryError",
           "NotFoundError", "ValidationError", "BusinessRuleError"]
