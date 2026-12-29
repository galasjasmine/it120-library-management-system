"""MODEL layer: the database tables, defined with SQLAlchemy.

Models only describe data. They do not query the database themselves;
all reading and writing goes through the repositories (app/repositories).
"""
from datetime import date
from decimal import Decimal

from .extensions import db


class Book(db.Model):
    __tablename__ = "books"

    id = db.Column(db.Integer, primary_key=True)
    isbn = db.Column(db.String(20), unique=True, nullable=False)
    title = db.Column(db.String(200), nullable=False)
    author = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(80))
    published_year = db.Column(db.Integer)
    total_copies = db.Column(db.Integer, nullable=False, default=1)
    available_copies = db.Column(db.Integer, nullable=False, default=1)

    loans = db.relationship("Loan", back_populates="book", cascade="all, delete-orphan")

    @property
    def borrowed_copies(self) -> int:
        return (self.total_copies or 0) - (self.available_copies or 0)

    def __repr__(self) -> str:
        return f"<Book {self.id} {self.title!r}>"


class Member(db.Model):
    __tablename__ = "members"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    phone = db.Column(db.String(30))
    joined_on = db.Column(db.Date, nullable=False, default=date.today)

    loans = db.relationship("Loan", back_populates="member", cascade="all, delete-orphan")

    @property
    def code(self) -> str:
        """Library card number shown in the UI, e.g. LIB-00007."""
        return f"LIB-{self.id:05d}" if self.id else "LIB-NEW"

    def __repr__(self) -> str:
        return f"<Member {self.id} {self.full_name!r}>"


class Loan(db.Model):
    __tablename__ = "loans"

    id = db.Column(db.Integer, primary_key=True)
    book_id = db.Column(db.Integer, db.ForeignKey("books.id"), nullable=False)
    member_id = db.Column(db.Integer, db.ForeignKey("members.id"), nullable=False)
    borrowed_on = db.Column(db.Date, nullable=False)
    due_date = db.Column(db.Date, nullable=False)
    returned_on = db.Column(db.Date)
    fine = db.Column(db.Numeric(10, 2), nullable=False, default=Decimal("0.00"))

    book = db.relationship("Book", back_populates="loans")
    member = db.relationship("Member", back_populates="loans")

    @property
    def is_returned(self) -> bool:
        return self.returned_on is not None

    def days_overdue(self, today: date) -> int:
        end = self.returned_on or today
        return max(0, (end - self.due_date).days)

    @property
    def is_overdue(self) -> bool:
        return not self.is_returned and date.today() > self.due_date

    @property
    def status(self) -> str:
        if self.is_returned:
            return "Returned"
        return "Overdue" if self.is_overdue else "Borrowed"

    def __repr__(self) -> str:
        return f"<Loan {self.id} book={self.book_id} member={self.member_id}>"
