"""CONTROLLER: member pages."""
from flask import Blueprint, flash, redirect, render_template, request, url_for

from ..services import LibraryError, get_library_service

bp = Blueprint("members", __name__, url_prefix="/members")


@bp.route("/")
def index():
    q = request.args.get("q", "")
    service = get_library_service()
    members = service.list_members(q)
    active = {m.id: service.active_loan_count(m.id) for m in members}
    return render_template("members/index.html", members=members, active=active, q=q)


@bp.route("/<int:member_id>")
def detail(member_id):
    service = get_library_service()
    member = service.get_member(member_id)
    return render_template("members/detail.html", member=member,
                           loans=service.member_loans(member_id),
                           max_loans=service.max_active_loans)


@bp.route("/new", methods=["GET", "POST"])
def create():
    if request.method == "POST":
        try:
            member = get_library_service().create_member(request.form)
            flash(f"Member {member.full_name} registered with card {member.code}.", "success")
            return redirect(url_for("members.detail", member_id=member.id))
        except LibraryError as exc:
            flash(str(exc), "error")
        return render_template("members/form.html", values=request.form, member=None), 400
    return render_template("members/form.html", values={}, member=None)


@bp.route("/<int:member_id>/edit", methods=["GET", "POST"])
def edit(member_id):
    service = get_library_service()
    member = service.get_member(member_id)
    if request.method == "POST":
        try:
            service.update_member(member_id, request.form)
            flash("Member details updated.", "success")
            return redirect(url_for("members.detail", member_id=member_id))
        except LibraryError as exc:
            flash(str(exc), "error")
        return render_template("members/form.html", values=request.form, member=member), 400
    values = {"full_name": member.full_name, "email": member.email, "phone": member.phone or ""}
    return render_template("members/form.html", values=values, member=member)


@bp.route("/<int:member_id>/delete", methods=["POST"])
def delete(member_id):
    try:
        get_library_service().delete_member(member_id)
        flash("Member deleted.", "success")
        return redirect(url_for("members.index"))
    except LibraryError as exc:
        flash(str(exc), "error")
        return redirect(url_for("members.detail", member_id=member_id))
