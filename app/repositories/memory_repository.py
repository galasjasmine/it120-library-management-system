"""REPOSITORY PATTERN - a second implementation that keeps data in Python dicts.

It implements exactly the same interfaces as the SQLAlchemy repositories, so
the LibraryService works with it unchanged. The unit tests use it to check
the borrowing rules quickly, without starting PostgreSQL.
"""
from datetime import date
from typing import Optional

from ..models import Book, Loan, Member
from .base import BookRepository, LoanRepository, MemberRepository


class InMemoryRepository:
    def __init__(self):
        self._items: dict[int, object] = {}
        self._next_id = 1

    def get(self, entity_id: int):
        return self._items.get(entity_id)

    def all(self):
        return sorted(self._items.values(), key=lambda e: e.id, reverse=True)

    def add(self, entity):
        if entity.id is None:
            entity.id = self._next_id
            self._next_id += 1
        self._items[entity.id] = entity
        return entity

    def delete(self, entity) -> None:
        self._items.pop(entity.id, None)

    def count(self) -> int:
        return len(self._items)

    def commit(self) -> None:
        pass  # nothing to save: changes are already in the dict

    def rollback(self) -> None:
        pass


def _contains(term: str, *values) -> bool:
    term = term.lower()
    return any(term in (v or "").lower() for v in values)


class InMemoryBookRepository(InMemoryRepository, BookRepository):
    def search(self, term: str) -> list[Book]:
        return [b for b in self.all() if _contains(term, b.title, b.author, b.isbn, b.category)]

    def get_by_isbn(self, isbn: str) -> Optional[Book]:
        return next((b for b in self._items.values() if b.isbn == isbn), None)

    def total_copies(self) -> int:
        return sum(b.total_copies for b in self._items.values())

    def available_copies(self) -> int:
        return sum(b.available_copies for b in self._items.values())


class InMemoryMemberRepository(InMemoryRepository, MemberRepository):
    def search(self, term: str) -> list[Member]:
        return [m for m in self.all() if _contains(term, m.full_name, m.email, m.phone)]

    def get_by_email(self, email: str) -> Optional[Member]:
        return next((m for m in self._items.values() if m.email.lower() == email.lower()), None)


class InMemoryLoanRepository(InMemoryRepository, LoanRepository):
    def _active(self) -> list[Loan]:
        return [l for l in self.all() if l.returned_on is None]

    def list_by_status(self, status: str, today: date) -> list[Loan]:
        if status == "active":
            return self._active()
        if status == "overdue":
            return [l for l in self._active() if l.due_date < today]
        if status == "returned":
            return [l for l in self.all() if l.returned_on is not None]
        return self.all()

    def list_for_member(self, member_id: int) -> list[Loan]:
        return [l for l in self.all() if l.member_id == member_id]

    def count_active_for_member(self, member_id: int) -> int:
        return sum(1 for l in self._active() if l.member_id == member_id)

    def count_active_for_book(self, book_id: int) -> int:
        return sum(1 for l in self._active() if l.book_id == book_id)

    def has_active_loan(self, member_id: int, book_id: int) -> bool:
        return any(l.member_id == member_id and l.book_id == book_id for l in self._active())

    def count_active(self) -> int:
        return len(self._active())

    def count_overdue(self, today: date) -> int:
        return sum(1 for l in self._active() if l.due_date < today)

    def recent(self, limit: int) -> list[Loan]:
        return self.all()[:limit]
