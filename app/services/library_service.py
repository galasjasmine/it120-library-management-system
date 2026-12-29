"""SERVICE layer: the library's business rules.

LibraryService receives its repositories through the constructor
(dependency injection). It never imports SQLAlchemy or writes SQL; it only
calls repository methods. That is what lets the same rules run against
PostgreSQL in Docker and against in-memory repositories in the unit tests.
"""
from datetime import date, timedelta
from decimal import Decimal
from typing import Callable, Mapping

from ..models import Book, Loan, Member
from ..repositories.base import BookRepository, LoanRepository, MemberRepository
from .exceptions import BusinessRuleError, NotFoundError, ValidationError

LOAN_STATUSES = ("active", "overdue", "returned", "all")


class LibraryService:
    def __init__(
        self,
        books: BookRepository,
        members: MemberRepository,
        loans: LoanRepository,
        *,
        loan_days: int = 14,
        max_active_loans: int = 3,
        fine_per_day: Decimal = Decimal("5.00"),
        clock: Callable[[], date] = date.today,
    ):
        self.books = books
        self.members = members
        self.loans = loans
        self.loan_days = loan_days
        self.max_active_loans = max_active_loans
        self.fine_per_day = Decimal(fine_per_day)
        self.clock = clock  # injectable so tests can "travel in time"

    # ------------------------------------------------------------------ dashboard
    def dashboard_stats(self) -> dict:
        today = self.clock()
        return {
            "titles": self.books.count(),
            "total_copies": self.books.total_copies(),
            "available_copies": self.books.available_copies(),
            "members": self.members.count(),
            "active_loans": self.loans.count_active(),
            "overdue_loans": self.loans.count_overdue(today),
        }

    def recent_loans(self, limit: int = 6) -> list[Loan]:
        return self.loans.recent(limit)

    def overdue_loans(self) -> list[Loan]:
        return self.loans.list_by_status("overdue", self.clock())

    # ---------------------------------------------------------------------- books
    def list_books(self, search: str = "") -> list[Book]:
        search = (search or "").strip()
        return self.books.search(search) if search else self.books.all()

    def get_book(self, book_id: int) -> Book:
        book = self.books.get(book_id)
        if book is None:
            raise NotFoundError(f"Book #{book_id} was not found.")
        return book

    def create_book(self, data: Mapping) -> Book:
        fields = self._clean_book(data)
        if self.books.get_by_isbn(fields["isbn"]):
            raise ValidationError(f"A book with ISBN {fields['isbn']} already exists.")
        book = Book(**fields, available_copies=fields["total_copies"])
        self.books.add(book)
        self.books.commit()
        return book

    def update_book(self, book_id: int, data: Mapping) -> Book:
        book = self.get_book(book_id)
        fields = self._clean_book(data)
        other = self.books.get_by_isbn(fields["isbn"])
        if other and other.id != book.id:
            raise ValidationError(f"A book with ISBN {fields['isbn']} already exists.")

        borrowed = self.loans.count_active_for_book(book.id)
        if fields["total_copies"] < borrowed:
            raise BusinessRuleError(
                f"{borrowed} copies are currently borrowed, so total copies "
                f"cannot be less than {borrowed}."
            )
        for key, value in fields.items():
            setattr(book, key, value)
        book.available_copies = fields["total_copies"] - borrowed
        self.books.commit()
        return book

    def delete_book(self, book_id: int) -> None:
        book = self.get_book(book_id)
        if self.loans.count_active_for_book(book.id):
            raise BusinessRuleError("This book has copies on loan. Wait until they are returned.")
        self.books.delete(book)
        self.books.commit()

    @staticmethod
    def _clean_book(data: Mapping) -> dict:
        isbn = (data.get("isbn") or "").strip().replace(" ", "")
        title = (data.get("title") or "").strip()
        author = (data.get("author") or "").strip()
        category = (data.get("category") or "").strip() or None
        if not isbn or not title or not author:
            raise ValidationError("ISBN, title and author are required.")
        if len(isbn) > 20:
            raise ValidationError("ISBN must be at most 20 characters.")

        year_raw = str(data.get("published_year") or "").strip()
        year = None
        if year_raw:
            if not year_raw.isdigit() or not (1000 <= int(year_raw) <= date.today().year + 1):
                raise ValidationError("Published year must be a valid 4-digit year.")
            year = int(year_raw)

        copies_raw = str(data.get("total_copies") or "1").strip()
        if not copies_raw.isdigit() or not (1 <= int(copies_raw) <= 1000):
            raise ValidationError("Total copies must be a whole number from 1 to 1000.")

        return {"isbn": isbn, "title": title, "author": author, "category": category,
                "published_year": year, "total_copies": int(copies_raw)}

    # -------------------------------------------------------------------- members
    def list_members(self, search: str = "") -> list[Member]:
        search = (search or "").strip()
        return self.members.search(search) if search else self.members.all()

    def get_member(self, member_id: int) -> Member:
        member = self.members.get(member_id)
        if member is None:
            raise NotFoundError(f"Member #{member_id} was not found.")
        return member

    def member_loans(self, member_id: int) -> list[Loan]:
        return self.loans.list_for_member(member_id)

    def active_loan_count(self, member_id: int) -> int:
        return self.loans.count_active_for_member(member_id)

    def create_member(self, data: Mapping) -> Member:
        fields = self._clean_member(data)
        if self.members.get_by_email(fields["email"]):
            raise ValidationError(f"The email {fields['email']} is already registered.")
        member = Member(**fields, joined_on=self.clock())
        self.members.add(member)
        self.members.commit()
        return member

    def update_member(self, member_id: int, data: Mapping) -> Member:
        member = self.get_member(member_id)
        fields = self._clean_member(data)
        other = self.members.get_by_email(fields["email"])
        if other and other.id != member.id:
            raise ValidationError(f"The email {fields['email']} is already registered.")
        for key, value in fields.items():
            setattr(member, key, value)
        self.members.commit()
        return member

    def delete_member(self, member_id: int) -> None:
        member = self.get_member(member_id)
        if self.loans.count_active_for_member(member.id):
            raise BusinessRuleError("This member still has borrowed books. Return them first.")
        self.members.delete(member)
        self.members.commit()

    @staticmethod
    def _clean_member(data: Mapping) -> dict:
        full_name = (data.get("full_name") or "").strip()
        email = (data.get("email") or "").strip().lower()
        phone = (data.get("phone") or "").strip() or None
        if not full_name or not email:
            raise ValidationError("Full name and email are required.")
        if "@" not in email or "." not in email.split("@")[-1]:
            raise ValidationError("Please enter a valid email address.")
        return {"full_name": full_name, "email": email, "phone": phone}

    # ---------------------------------------------------------------------- loans
    def list_loans(self, status: str = "active") -> list[Loan]:
        if status not in LOAN_STATUSES:
            status = "active"
        return self.loans.list_by_status(status, self.clock())

    def borrow_book(self, book_id: int, member_id: int) -> Loan:
        """Lend one copy of a book to a member, enforcing the library rules."""
        book = self.get_book(book_id)
        member = self.get_member(member_id)

        if book.available_copies <= 0:
            raise BusinessRuleError(f'No copies of "{book.title}" are available right now.')
        if self.loans.has_active_loan(member.id, book.id):
            raise BusinessRuleError(f"{member.full_name} already has a copy of this book.")
        if self.loans.count_active_for_member(member.id) >= self.max_active_loans:
            raise BusinessRuleError(
                f"{member.full_name} has reached the limit of {self.max_active_loans} borrowed books."
            )

        today = self.clock()
        loan = Loan(book_id=book.id, member_id=member.id, borrowed_on=today,
                    due_date=today + timedelta(days=self.loan_days), fine=Decimal("0.00"))
        book.available_copies -= 1
        self.loans.add(loan)
        self.loans.commit()  # book update + new loan are saved together
        return loan

    def return_book(self, loan_id: int) -> Loan:
        """Mark a loan as returned, put the copy back and compute any late fine."""
        loan = self.loans.get(loan_id)
        if loan is None:
            raise NotFoundError(f"Loan #{loan_id} was not found.")
        if loan.returned_on is not None:
            raise BusinessRuleError("This book has already been returned.")

        today = self.clock()
        loan.returned_on = today
        loan.fine = self.fine_per_day * loan.days_overdue(today)
        book = self.get_book(loan.book_id)
        book.available_copies += 1
        self.loans.commit()
        return loan
