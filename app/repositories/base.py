"""REPOSITORY PATTERN - the abstract interfaces.

A repository acts like an in-memory collection of objects. The rest of the
application (the service layer) depends ONLY on these interfaces, never on
SQLAlchemy, SQL, or PostgreSQL directly.

Concrete implementations:
    * sqlalchemy_repository.py  -> real PostgreSQL database (used by the app)
    * memory_repository.py      -> plain Python dicts (used by unit tests)
"""
from abc import ABC, abstractmethod
from datetime import date
from typing import Generic, Optional, TypeVar

from ..models import Book, Loan, Member

T = TypeVar("T")


class Repository(ABC, Generic[T]):
    """Operations every repository supports, whatever the entity type."""

    @abstractmethod
    def get(self, entity_id: int) -> Optional[T]:
        """Return the entity with this id, or None."""

    @abstractmethod
    def all(self) -> list[T]:
        """Return every entity."""

    @abstractmethod
    def add(self, entity: T) -> T:
        """Store a new entity (it receives an id)."""

    @abstractmethod
    def delete(self, entity: T) -> None:
        """Remove an entity."""

    @abstractmethod
    def count(self) -> int:
        """Number of stored entities."""

    @abstractmethod
    def commit(self) -> None:
        """Save all pending changes permanently."""

    @abstractmethod
    def rollback(self) -> None:
        """Discard all pending changes."""


class BookRepository(Repository[Book], ABC):
    @abstractmethod
    def search(self, term: str) -> list[Book]:
        """Books whose title, author, ISBN or category contains the term."""

    @abstractmethod
    def get_by_isbn(self, isbn: str) -> Optional[Book]:
        """Return the book with this ISBN, or None."""

    @abstractmethod
    def total_copies(self) -> int:
        """Sum of all copies in the library."""

    @abstractmethod
    def available_copies(self) -> int:
        """Sum of copies currently on the shelf."""


class MemberRepository(Repository[Member], ABC):
    @abstractmethod
    def search(self, term: str) -> list[Member]:
        """Members whose name, email or phone contains the term."""

    @abstractmethod
    def get_by_email(self, email: str) -> Optional[Member]:
        """Return the member with this email (case-insensitive), or None."""


class LoanRepository(Repository[Loan], ABC):
    @abstractmethod
    def list_by_status(self, status: str, today: date) -> list[Loan]:
        """status is one of: all, active, overdue, returned."""

    @abstractmethod
    def list_for_member(self, member_id: int) -> list[Loan]:
        """All loans of one member, newest first."""

    @abstractmethod
    def count_active_for_member(self, member_id: int) -> int:
        """Loans the member has not yet returned."""

    @abstractmethod
    def count_active_for_book(self, book_id: int) -> int:
        """Copies of this book that are currently borrowed."""

    @abstractmethod
    def has_active_loan(self, member_id: int, book_id: int) -> bool:
        """True if the member currently has this book."""

    @abstractmethod
    def count_active(self) -> int:
        """All loans not yet returned."""

    @abstractmethod
    def count_overdue(self, today: date) -> int:
        """Unreturned loans past their due date."""

    @abstractmethod
    def recent(self, limit: int) -> list[Loan]:
        """The most recent loans."""
