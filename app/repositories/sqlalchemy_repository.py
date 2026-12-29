"""REPOSITORY PATTERN - concrete implementation backed by SQLAlchemy/PostgreSQL.

This is the ONLY place in the application that writes database queries.
If the database or ORM ever changes, only this file needs to change.
"""
from datetime import date
from typing import Optional

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..models import Book, Loan, Member
from .base import BookRepository, LoanRepository, MemberRepository


class SqlAlchemyRepository:
    """Generic CRUD code shared by every SQLAlchemy repository (code reuse)."""

    model = None  # set by each subclass

    def __init__(self, session: Session):
        self.session = session

    def get(self, entity_id: int):
        return self.session.get(self.model, entity_id)

    def all(self):
        return list(self.session.scalars(select(self.model).order_by(self.model.id.desc())))

    def add(self, entity):
        self.session.add(entity)
        self.session.flush()  # assigns the primary key without committing yet
        return entity

    def delete(self, entity) -> None:
        self.session.delete(entity)
        self.session.flush()

    def count(self) -> int:
        return self.session.scalar(select(func.count()).select_from(self.model)) or 0

    def commit(self) -> None:
        self.session.commit()

    def rollback(self) -> None:
        self.session.rollback()


class SqlAlchemyBookRepository(SqlAlchemyRepository, BookRepository):
    model = Book

    def all(self) -> list[Book]:
        return list(self.session.scalars(select(Book).order_by(Book.title)))

    def search(self, term: str) -> list[Book]:
        like = f"%{term}%"
        stmt = (
            select(Book)
            .where(or_(Book.title.ilike(like), Book.author.ilike(like),
                       Book.isbn.ilike(like), Book.category.ilike(like)))
            .order_by(Book.title)
        )
        return list(self.session.scalars(stmt))

    def get_by_isbn(self, isbn: str) -> Optional[Book]:
        return self.session.scalar(select(Book).where(Book.isbn == isbn))

    def total_copies(self) -> int:
        return self.session.scalar(select(func.coalesce(func.sum(Book.total_copies), 0)))

    def available_copies(self) -> int:
        return self.session.scalar(select(func.coalesce(func.sum(Book.available_copies), 0)))


class SqlAlchemyMemberRepository(SqlAlchemyRepository, MemberRepository):
    model = Member

    def all(self) -> list[Member]:
        return list(self.session.scalars(select(Member).order_by(Member.full_name)))

    def search(self, term: str) -> list[Member]:
        like = f"%{term}%"
        stmt = (
            select(Member)
            .where(or_(Member.full_name.ilike(like), Member.email.ilike(like),
                       Member.phone.ilike(like)))
            .order_by(Member.full_name)
        )
        return list(self.session.scalars(stmt))

    def get_by_email(self, email: str) -> Optional[Member]:
        return self.session.scalar(select(Member).where(func.lower(Member.email) == email.lower()))


class SqlAlchemyLoanRepository(SqlAlchemyRepository, LoanRepository):
    model = Loan

    def _newest_first(self):
        return select(Loan).order_by(Loan.borrowed_on.desc(), Loan.id.desc())

    def all(self) -> list[Loan]:
        return list(self.session.scalars(self._newest_first()))

    def list_by_status(self, status: str, today: date) -> list[Loan]:
        stmt = self._newest_first()
        if status == "active":
            stmt = stmt.where(Loan.returned_on.is_(None))
        elif status == "overdue":
            stmt = stmt.where(Loan.returned_on.is_(None), Loan.due_date < today)
        elif status == "returned":
            stmt = stmt.where(Loan.returned_on.is_not(None))
        return list(self.session.scalars(stmt))

    def list_for_member(self, member_id: int) -> list[Loan]:
        return list(self.session.scalars(self._newest_first().where(Loan.member_id == member_id)))

    def _count(self, *conditions) -> int:
        return self.session.scalar(select(func.count(Loan.id)).where(*conditions)) or 0

    def count_active_for_member(self, member_id: int) -> int:
        return self._count(Loan.member_id == member_id, Loan.returned_on.is_(None))

    def count_active_for_book(self, book_id: int) -> int:
        return self._count(Loan.book_id == book_id, Loan.returned_on.is_(None))

    def has_active_loan(self, member_id: int, book_id: int) -> bool:
        return self._count(Loan.member_id == member_id, Loan.book_id == book_id,
                           Loan.returned_on.is_(None)) > 0

    def count_active(self) -> int:
        return self._count(Loan.returned_on.is_(None))

    def count_overdue(self, today: date) -> int:
        return self._count(Loan.returned_on.is_(None), Loan.due_date < today)

    def recent(self, limit: int) -> list[Loan]:
        return list(self.session.scalars(self._newest_first().limit(limit)))
