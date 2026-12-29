"""Command-line tasks run by docker-entrypoint.sh: `flask init-db` and `flask seed-db`."""
import time
from datetime import date, timedelta
from decimal import Decimal

import click
from sqlalchemy.exc import OperationalError

from .extensions import db
from .models import Book, Loan, Member
from .repositories import (SqlAlchemyBookRepository, SqlAlchemyLoanRepository,
                           SqlAlchemyMemberRepository)

SAMPLE_BOOKS = [
    ("9780132350884", "Clean Code", "Robert C. Martin", "Software Engineering", 2008, 3),
    ("9780201633610", "Design Patterns", "Gamma, Helm, Johnson, Vlissides", "Software Engineering", 1994, 2),
    ("9780134685991", "Effective Java", "Joshua Bloch", "Programming", 2018, 2),
    ("9781492051367", "Fluent Python", "Luciano Ramalho", "Programming", 2022, 2),
    ("9781098131821", "Docker: Up & Running", "Sean P. Kane, Karl Matthias", "DevOps", 2023, 3),
    ("9780321125217", "Domain-Driven Design", "Eric Evans", "Software Engineering", 2003, 1),
    ("9780262046305", "Introduction to Algorithms", "Cormen, Leiserson, Rivest, Stein", "Computer Science", 2022, 2),
    ("9780061120084", "To Kill a Mockingbird", "Harper Lee", "Fiction", 1960, 2),
    ("9789712726279", "Noli Me Tangere", "José Rizal", "Philippine Literature", 1887, 4),
    ("9789712726286", "El Filibusterismo", "José Rizal", "Philippine Literature", 1891, 3),
]

SAMPLE_MEMBERS = [
    ("Maria Santos", "maria.santos@example.com", "0917 123 4567"),
    ("Juan Dela Cruz", "juan.delacruz@example.com", "0918 234 5678"),
    ("Angela Reyes", "angela.reyes@example.com", "0919 345 6789"),
    ("Paolo Mendoza", "paolo.mendoza@example.com", "0920 456 7890"),
    ("Kristine Lim", "kristine.lim@example.com", None),
]


def register_cli(app):
    @app.cli.command("init-db")
    @click.option("--retries", default=15, help="Attempts while waiting for the database.")
    def init_db(retries):
        """Create the tables if they do not exist yet (safe to run every start)."""
        for attempt in range(1, retries + 1):
            try:
                db.create_all()
                click.echo("Database tables are ready.")
                return
            except OperationalError:
                click.echo(f"Database not reachable yet (attempt {attempt}/{retries}); retrying...")
                time.sleep(2)
        raise click.ClickException("Could not connect to the database.")

    @app.cli.command("seed-db")
    def seed_db():
        """Insert sample books, members and loans, only if the database is empty."""
        books = SqlAlchemyBookRepository(db.session)
        members = SqlAlchemyMemberRepository(db.session)
        loans = SqlAlchemyLoanRepository(db.session)
        if books.count() or members.count():
            click.echo("Database already has data; skipping seed.")
            return

        today = date.today()
        book_objs = [
            books.add(Book(isbn=i, title=t, author=a, category=c, published_year=y,
                           total_copies=n, available_copies=n))
            for i, t, a, c, y, n in SAMPLE_BOOKS
        ]
        member_objs = [
            members.add(Member(full_name=n, email=e, phone=p, joined_on=today - timedelta(days=60)))
            for n, e, p in SAMPLE_MEMBERS
        ]
        # (book index, member index, borrowed N days ago, returned N days ago or None)
        sample_loans = [(0, 0, 3, None), (4, 1, 5, None), (8, 2, 20, None),
                        (1, 3, 30, 18), (2, 0, 25, 10)]
        for b, m, borrowed_ago, returned_ago in sample_loans:
            borrowed_on = today - timedelta(days=borrowed_ago)
            due = borrowed_on + timedelta(days=app.config["LOAN_DAYS"])
            returned_on = today - timedelta(days=returned_ago) if returned_ago is not None else None
            fine = Decimal("0.00")
            if returned_on and returned_on > due:
                fine = app.config["FINE_PER_DAY"] * (returned_on - due).days
            loans.add(Loan(book_id=book_objs[b].id, member_id=member_objs[m].id,
                           borrowed_on=borrowed_on, due_date=due, returned_on=returned_on, fine=fine))
            if returned_on is None:
                book_objs[b].available_copies -= 1
        loans.commit()
        click.echo(f"Seeded {len(book_objs)} books, {len(member_objs)} members, "
                   f"{len(sample_loans)} loans.")
