"""CONTROLLER: borrowing and returning books."""
from flask import Blueprint, flash, redirect, render_template, request, url_for

from ..services import LOAN_STATUSES, LibraryError, get_library_service

bp = Blueprint("loans", __name__, url_prefix="/loans")


@bp.route("/")
def index():
    status = request.args.get("status", "active")
    if status not in LOAN_STATUSES:
        status = "active"
    loans = get_library_service().list_loans(status)
    return render_template("loans/index.html", loans=loans, status=status, statuses=LOAN_STATUSES)


@bp.route("/borrow", methods=["GET", "POST"])
def borrow():
    service = get_library_service()
    if request.method == "POST":
        try:
            loan = service.borrow_book(
                book_id=int(request.form.get("book_id") or 0),
                member_id=int(request.form.get("member_id") or 0),
            )
            flash(f"Book borrowed. Due on {loan.due_date:%B %d, %Y}.", "success")
            return redirect(url_for("loans.index"))
        except (LibraryError, ValueError) as exc:
            message = str(exc) if isinstance(exc, LibraryError) else "Please choose a book and a member."
            flash(message, "error")
    available_books = [b for b in service.list_books() if b.available_copies > 0]
    return render_template(
        "loans/borrow.html",
        books=available_books,
        members=service.list_members(),
        selected_book=request.values.get("book_id", type=int),
        selected_member=request.values.get("member_id", type=int),
        loan_days=service.loan_days,
        max_loans=service.max_active_loans,
    )


@bp.route("/<int:loan_id>/return", methods=["POST"])
def return_book(loan_id):
    try:
        loan = get_library_service().return_book(loan_id)
        if loan.fine > 0:
            flash(f"Book returned late. Fine due: ₱{loan.fine:,.2f}", "warning")
        else:
            flash("Book returned on time. Thank you!", "success")
    except LibraryError as exc:
        flash(str(exc), "error")
    next_url = request.form.get("next", "")
    if not next_url.startswith("/") or next_url.startswith("//"):
        next_url = url_for("loans.index")  # only allow redirects within this site
    return redirect(next_url)
