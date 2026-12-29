"""Smoke tests for the web pages, using a throwaway SQLite database.

The production app uses PostgreSQL in Docker; SQLite is used here only so the
pages can be tested quickly without starting containers.
"""
import pytest

from app import create_app
from app.extensions import db


@pytest.fixture
def client():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://",
                      "SECRET_KEY": "test"})
    with app.app_context():
        db.create_all()
        app.test_cli_runner().invoke(args=["seed-db"])
    yield app.test_client()


@pytest.mark.parametrize("path", ["/", "/books/", "/books/?q=rizal", "/books/new",
                                  "/books/1/edit", "/members/", "/members/1",
                                  "/members/new", "/loans/", "/loans/?status=all",
                                  "/loans/?status=overdue", "/loans/borrow"])
def test_pages_load(client, path):
    response = client.get(path)
    assert response.status_code == 200, path


def test_health_reports_database_connected(client):
    data = client.get("/health").get_json()
    assert data["database"] == "connected"


def test_borrow_and_return_flow(client):
    response = client.post("/loans/borrow", data={"book_id": 2, "member_id": 5},
                           follow_redirects=True)
    assert b"Book borrowed" in response.data

    response = client.post("/members/new", data={"full_name": "Test User",
                                                 "email": "test@example.com"},
                           follow_redirects=True)
    assert b"LIB-00006" in response.data


def test_validation_error_is_shown(client):
    response = client.post("/books/new", data={"isbn": "", "title": "", "author": ""})
    assert response.status_code == 400
    assert b"required" in response.data


def test_unknown_book_gives_404(client):
    assert client.get("/books/999/edit").status_code == 404
