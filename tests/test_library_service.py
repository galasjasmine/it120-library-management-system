"""Unit tests for the business rules.

These tests show the main benefit of the Repository Pattern: LibraryService is
given IN-MEMORY repositories, so the rules are tested with no database at all.
"""
from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.repositories import (InMemoryBookRepository, InMemoryLoanRepository,
                              InMemoryMemberRepository)
from app.services.exceptions import BusinessRuleError, NotFoundError, ValidationError
from app.services.library_service import LibraryService


class FakeClock:
    """Lets a test move the date forward to simulate late returns."""

    def __init__(self, today: date):
        self.today = today

    def __call__(self) -> date:
        return self.today


@pytest.fixture
def clock():
    return FakeClock(date(2026, 12, 1))


@pytest.fixture
def service(clock):
    return LibraryService(
        InMemoryBookRepository(), InMemoryMemberRepository(), InMemoryLoanRepository(),
        loan_days=14, max_active_loans=2, fine_per_day=Decimal("5.00"), clock=clock,
    )


def add_book(service, isbn="111", copies=1, title="Clean Code"):
    return service.create_book({"isbn": isbn, "title": title, "author": "R. Martin",
                                "total_copies": copies})


def add_member(service, email="ana@example.com"):
    return service.create_member({"full_name": "Ana Cruz", "email": email})


def test_borrow_reduces_available_copies_and_sets_due_date(service):
    book = add_book(service, copies=2)
    member = add_member(service)

    loan = service.borrow_book(book.id, member.id)

    assert book.available_copies == 1
    assert loan.due_date == date(2026, 12, 15)
    assert service.dashboard_stats()["active_loans"] == 1


def test_cannot_borrow_when_no_copies_left(service):
    book = add_book(service, copies=1)
    service.borrow_book(book.id, add_member(service, "a@example.com").id)

    with pytest.raises(BusinessRuleError, match="No copies"):
        service.borrow_book(book.id, add_member(service, "b@example.com").id)


def test_member_cannot_borrow_same_book_twice(service):
    book = add_book(service, copies=3)
    member = add_member(service)
    service.borrow_book(book.id, member.id)

    with pytest.raises(BusinessRuleError, match="already has"):
        service.borrow_book(book.id, member.id)


def test_member_loan_limit_is_enforced(service):
    member = add_member(service)
    for i in range(2):
        service.borrow_book(add_book(service, isbn=f"isbn-{i}").id, member.id)

    with pytest.raises(BusinessRuleError, match="limit of 2"):
        service.borrow_book(add_book(service, isbn="isbn-3").id, member.id)


def test_on_time_return_has_no_fine(service, clock):
    book = add_book(service)
    loan = service.borrow_book(book.id, add_member(service).id)

    clock.today += timedelta(days=14)
    returned = service.return_book(loan.id)

    assert returned.fine == Decimal("0.00")
    assert book.available_copies == 1


def test_late_return_charges_fine_per_day(service, clock):
    loan = service.borrow_book(add_book(service).id, add_member(service).id)

    clock.today += timedelta(days=17)  # 3 days late
    assert service.dashboard_stats()["overdue_loans"] == 1
    returned = service.return_book(loan.id)

    assert returned.fine == Decimal("15.00")


def test_cannot_return_twice(service):
    loan = service.borrow_book(add_book(service).id, add_member(service).id)
    service.return_book(loan.id)

    with pytest.raises(BusinessRuleError, match="already been returned"):
        service.return_book(loan.id)


def test_duplicate_isbn_and_email_are_rejected(service):
    add_book(service, isbn="999")
    add_member(service, "same@example.com")

    with pytest.raises(ValidationError):
        add_book(service, isbn="999")
    with pytest.raises(ValidationError):
        add_member(service, "SAME@example.com")


def test_cannot_delete_book_or_member_with_active_loan(service):
    book = add_book(service)
    member = add_member(service)
    service.borrow_book(book.id, member.id)

    with pytest.raises(BusinessRuleError):
        service.delete_book(book.id)
    with pytest.raises(BusinessRuleError):
        service.delete_member(member.id)


def test_total_copies_cannot_drop_below_borrowed(service):
    book = add_book(service, copies=2)
    service.borrow_book(book.id, add_member(service, "a@example.com").id)
    service.borrow_book(book.id, add_member(service, "b@example.com").id)

    with pytest.raises(BusinessRuleError):
        service.update_book(book.id, {"isbn": "111", "title": "Clean Code",
                                      "author": "R. Martin", "total_copies": 1})

    service.update_book(book.id, {"isbn": "111", "title": "Clean Code",
                                  "author": "R. Martin", "total_copies": 5})
    assert book.available_copies == 3


def test_missing_records_raise_not_found(service):
    with pytest.raises(NotFoundError):
        service.get_book(42)
    with pytest.raises(NotFoundError):
        service.return_book(42)


def test_search_books(service):
    add_book(service, isbn="1", title="Noli Me Tangere")
    add_book(service, isbn="2", title="Docker Deep Dive")

    assert [b.title for b in service.list_books("docker")] == ["Docker Deep Dive"]
