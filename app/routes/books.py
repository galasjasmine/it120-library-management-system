"""CONTROLLER: book pages. Reads the request, calls the service, picks a view."""
from flask import Blueprint, flash, redirect, render_template, request, url_for

from ..services import LibraryError, get_library_service

bp = Blueprint("books", __name__, url_prefix="/books")


@bp.route("/")
def index():
    q = request.args.get("q", "")
    books = get_library_service().list_books(q)
    return render_template("books/index.html", books=books, q=q)


@bp.route("/new", methods=["GET", "POST"])
def create():
    if request.method == "POST":
        try:
            book = get_library_service().create_book(request.form)
            flash(f'Book "{book.title}" was added.', "success")
            return redirect(url_for("books.index"))
        except LibraryError as exc:
            flash(str(exc), "error")
        return render_template("books/form.html", values=request.form, book=None), 400
    return render_template("books/form.html", values={"total_copies": 1}, book=None)


@bp.route("/<int:book_id>/edit", methods=["GET", "POST"])
def edit(book_id):
    service = get_library_service()
    book = service.get_book(book_id)
    if request.method == "POST":
        try:
            service.update_book(book_id, request.form)
            flash(f'Book "{book.title}" was updated.', "success")
            return redirect(url_for("books.index"))
        except LibraryError as exc:
            flash(str(exc), "error")
        return render_template("books/form.html", values=request.form, book=book), 400
    values = {
        "isbn": book.isbn, "title": book.title, "author": book.author,
        "category": book.category or "", "published_year": book.published_year or "",
        "total_copies": book.total_copies,
    }
    return render_template("books/form.html", values=values, book=book)


@bp.route("/<int:book_id>/delete", methods=["POST"])
def delete(book_id):
    try:
        get_library_service().delete_book(book_id)
        flash("Book deleted.", "success")
    except LibraryError as exc:
        flash(str(exc), "error")
    return redirect(url_for("books.index"))
