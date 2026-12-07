"""Admin pages. Every route here sits behind require_admin except sign-in."""

import re

from flask import (
    abort,
    current_app,
    redirect,
    render_template,
    request,
    url_for,
)

from app import admin_auth, app, booking, park, request_db, tables

# A six-digit Confirmation code, exactly as stored. Anything else is a phone
# search, because the code search must be exact.
_CODE = re.compile(r"^[0-9]{6}$")


@app.after_request
def forbid_admin_page_caching(response):
    """
    Tell the browser to keep no copy of any Admin page.

    Without this, pressing Back after signing out re-shows the last Admin page
    from the browser's own cache, Guest phone numbers and all, even though the
    session has ended. The headers cover every Admin response, sign-in included.
    """
    if request.path == "/admin" or request.path.startswith("/admin/"):
        response.headers["Cache-Control"] = "no-store"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    """The shared credential's only way in. No Guest controls appear here."""
    message = None
    target = request.values.get("next", "")

    if request.method == "POST":
        if admin_auth.verify(request.form.get("password")):
            admin_auth.sign_in()
            return redirect(_safe_next(target))
        admin_auth.record_attempt(request_db.get_connection())
        message = "That password was not accepted. Check it and try again."

    return (
        render_template(
            "admin/login.html",
            park_name=park.PARK_NAME,
            message=message,
            next=target,
        ),
        401 if message else 200,
    )


@app.route("/admin/logout", methods=["POST"])
def admin_logout():
    """Clear the Admin session key; the next request needs the password again."""
    admin_auth.sign_out()
    return redirect(url_for("admin_login"))


@app.route("/admin")
@admin_auth.require_admin
def admin_grid():
    """The desk's lookup tool: one date's Bookings, or a search by code or phone."""
    return _bookings_page()


@app.route("/admin/bookings")
@admin_auth.require_admin
def admin_bookings():
    """The same lookup tool, addressed by its own URL."""
    return _bookings_page()


def _bookings_page():
    """
    The desk's lookup tool: one date's Bookings, or a search by code or phone.

    A date shows every Booking for it, cancelled ones included, so a released
    Slot can be explained. A search by six-digit code is exact; a search by
    phone compares digits only, so the punctuation a Guest typed is ignored.
    """
    connection = request_db.get_connection()
    query = (request.args.get("q") or "").strip()
    raw_date = request.args.get("date")
    default_day = park.default_date()
    message = None
    bookings = []
    selected_date = default_day

    if query:
        if _CODE.match(query):
            found = tables.booking_by_confirmation_code(connection, query)
            bookings = [found] if found else []
        else:
            digits = booking.phone_digits(query)
            if len(digits) < 3:
                message = (
                    "Search by a six-digit Confirmation code or at least three "
                    "digits of a phone number."
                )
            else:
                bookings = tables.bookings_by_phone(connection, digits)
    else:
        if raw_date:
            try:
                selected_date = park.parse_booking_date(raw_date)
            except park.InvalidBookingDate:
                message = (
                    f"{raw_date} is not a date the park takes bookings for. "
                    "Choose a date from today through "
                    f"{park.booking_window()[1].isoformat()}."
                )
        bookings = tables.bookings_on(connection, selected_date)

    return render_template(
        "admin/bookings.html",
        park_name=park.PARK_NAME,
        opening_hours=park.opening_hours_label(),
        selected_date=selected_date,
        first_date=park.booking_window()[0],
        last_date=park.booking_window()[1],
        query=query,
        message=message,
        bookings=bookings,
        idle_minutes=current_app.config["ADMIN_SESSION_IDLE_MINUTES"],
        attempts=admin_auth.recent_attempts(connection),
        slot_label=park.slot_label,
    )


@app.route("/admin/bookings/<int:booking_id>/contact", methods=["GET", "POST"])
@admin_auth.require_admin
def admin_edit_contact(booking_id):
    """
    Correct a Guest's name, phone or email; the Field, date and Slot never move.

    The form names no Field, date or Slot, and the UPDATE touches only the three
    contact columns, so an edit cannot move a Booking to another Slot.
    """
    connection = request_db.get_connection()
    record = tables.booking_by_id(connection, booking_id)
    if record is None:
        abort(404)

    form = {
        "guest_name": record["guest_name"],
        "guest_phone": record["guest_phone"],
        "guest_email": record["guest_email"] or "",
    }

    if request.method == "POST":
        form = request.form.to_dict()
        try:
            record = booking.update_contact(connection, booking_id, form)
        except booking.BookingRejected as rejected:
            return (
                render_template(
                    "admin/contact.html",
                    park_name=park.PARK_NAME,
                    opening_hours=park.opening_hours_label(),
                    booking=record,
                    form=form,
                    errors=rejected.errors,
                    limits=_contact_limits(),
                    slot_label=park.slot_label,
                ),
                422,
            )
        return redirect(
            url_for(
                "admin_bookings",
                date=record["booking_date"].isoformat(),
                saved=record["confirmation_code"],
            )
        )

    return render_template(
        "admin/contact.html",
        park_name=park.PARK_NAME,
        opening_hours=park.opening_hours_label(),
        booking=record,
        form=form,
        errors={},
        limits=_contact_limits(),
        slot_label=park.slot_label,
    )


def _contact_limits():
    return {
        "name": booking.NAME_MAX,
        "phone": booking.PHONE_MAX,
        "email": booking.EMAIL_MAX,
    }


def _safe_next(target):
    """Only same-site Admin paths are followed after signing in."""
    target = (target or "").rstrip("?")
    if target == "/admin" or target.startswith("/admin/"):
        if not target.startswith("/admin/login"):
            return target
    return url_for("admin_grid")
