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

from app import (
    admin_auth,
    app,
    availability,
    blocks,
    booking,
    fields,
    park,
    request_db,
    tables,
)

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


@app.route("/admin/grid")
@admin_auth.require_admin
def admin_grid_page():
    """
    The desk's grid: the same Slots the Guest grid shows, with who holds each.

    A cancelled Booking is not taken and is not shown in the cell, because the
    Slot is free again the moment the Cancellation is written.
    """
    connection = request_db.get_connection()
    raw_date = request.args.get("date")
    message = None
    day = park.default_date()

    if raw_date:
        try:
            day = park.parse_booking_date(raw_date)
        except park.InvalidBookingDate:
            message = (
                f"{raw_date} is not a date the park takes bookings for. "
                "Choose a date from today through "
                f"{park.booking_window()[1].isoformat()}."
            )

    grid = availability.build_grid(connection, day)
    holders = {
        (record["field_id"], record["slot_start_hour"]): record
        for record in tables.bookings_on(connection, day)
        if record["status"] == "confirmed"
    }

    return render_template(
        "admin/grid.html",
        park_name=park.PARK_NAME,
        opening_hours=park.opening_hours_label(),
        grid=grid,
        selected_date=day,
        first_date=park.booking_window()[0],
        last_date=park.booking_window()[1],
        message=message,
        holders=holders,
        status=availability,
        slot_label=park.slot_label,
        cancelled_code=request.args.get("cancelled"),
        blocked=request.args.get("blocked"),
        unblocked=request.args.get("unblocked"),
    )


@app.route("/admin/bookings/<int:booking_id>/cancel", methods=["GET", "POST"])
@admin_auth.require_admin
def admin_cancel_booking(booking_id):
    """
    Release a Booking with a reason; the row survives and the Slot frees up.

    The reason is required, so a Cancellation always records why the Slot was
    released. A Booking that is already cancelled is refused rather than
    overwritten, so exactly one reason is kept.
    """
    connection = request_db.get_connection()
    record = tables.booking_by_id(connection, booking_id)
    if record is None:
        abort(404)

    form = {"cancellation_reason": ""}
    status = 200

    if request.method == "POST":
        form = request.form.to_dict()
        try:
            booking.cancel(connection, booking_id, form)
        except booking.CancellationRejected as rejected:
            message = rejected.message
            status = 422
        except booking.AlreadyCancelled:
            message = (
                "That Booking is already cancelled, so its reason was left as "
                "it was."
            )
            status = 409
            # It may have been released by another Admin since this page loaded.
            record = tables.booking_by_id(connection, booking_id)
        else:
            destination = request.form.get("next") or url_for("admin_grid_page")
            if not _is_admin_path(destination):
                destination = url_for("admin_grid_page")
            separator = "&" if "?" in destination else "?"
            return redirect(
                f"{destination}{separator}cancelled={record['confirmation_code']}"
            )
    else:
        message = None

    return (
        render_template(
            "admin/cancel.html",
            park_name=park.PARK_NAME,
            opening_hours=park.opening_hours_label(),
            booking=record,
            form=form,
            message=message,
            reason_max=booking.REASON_MAX,
            next=request.values.get("next", ""),
            slot_label=park.slot_label,
        ),
        status,
    )


@app.route("/admin/fields")
@admin_auth.require_admin
def admin_fields():
    """Every Field, inactive ones included, with Edit and Delete for each."""
    connection = request_db.get_connection()
    return render_template(
        "admin/fields.html",
        park_name=park.PARK_NAME,
        opening_hours=park.opening_hours_label(),
        fields=tables.all_fields(connection),
        saved=request.args.get("saved"),
        created=request.args.get("created"),
        deleted=request.args.get("deleted"),
    )


@app.route("/admin/fields/new", methods=["GET", "POST"])
@admin_auth.require_admin
def admin_new_field():
    """Add a Field; an active one is bookable on the grid straight away."""
    connection = request_db.get_connection()
    form = {"name": "", "surface": "", "active": ""}
    errors = {}

    if request.method == "POST":
        form = request.form.to_dict()
        try:
            fields.create(connection, form)
        except fields.FieldRejected as rejected:
            errors = rejected.errors
        else:
            return redirect(url_for("admin_fields", created=form.get("name", "").strip()))

    return (
        render_template(
            "admin/field.html",
            park_name=park.PARK_NAME,
            opening_hours=park.opening_hours_label(),
            field=None,
            form=form,
            errors=errors,
            limits=_field_limits(),
        ),
        422 if errors else 200,
    )


@app.route("/admin/fields/<int:field_id>/edit", methods=["GET", "POST"])
@admin_auth.require_admin
def admin_edit_field(field_id):
    """Correct a Field's name, surface and active flag; both grids follow."""
    connection = request_db.get_connection()
    record = tables.field_by_id(connection, field_id)
    if record is None:
        abort(404)

    form = {
        "name": record["name"],
        "surface": record["surface"],
        "active": "1" if record["active"] else "",
    }
    errors = {}

    if request.method == "POST":
        form = request.form.to_dict()
        try:
            record = fields.update(connection, field_id, form)
        except fields.FieldRejected as rejected:
            errors = rejected.errors
        else:
            return redirect(
                url_for("admin_fields", saved=record["name"])
            )

    return (
        render_template(
            "admin/field.html",
            park_name=park.PARK_NAME,
            opening_hours=park.opening_hours_label(),
            field=record,
            form=form,
            errors=errors,
            limits=_field_limits(),
        ),
        422 if errors else 200,
    )


@app.route("/admin/fields/<int:field_id>/delete", methods=["GET", "POST"])
@admin_auth.require_admin
def admin_delete_field(field_id):
    """
    Delete a Field with no Bookings and no Blocks.

    A Field still in use is refused with a message naming what holds it; the
    row and its history are left exactly as they were.
    """
    connection = request_db.get_connection()
    record = tables.field_by_id(connection, field_id)
    if record is None:
        abort(404)

    counts = tables.field_references(connection, field_id)
    message = None
    status = 200

    if request.method == "POST":
        try:
            fields.remove(connection, field_id)
        except fields.FieldInUse as refused:
            message = refused.message
            status = 409
        else:
            return redirect(url_for("admin_fields", deleted=record["name"]))

    return (
        render_template(
            "admin/field_delete.html",
            park_name=park.PARK_NAME,
            opening_hours=park.opening_hours_label(),
            field=record,
            counts=counts,
            message=message,
        ),
        status,
    )


def _field_limits():
    return {"name": fields.NAME_MAX, "surface": fields.SURFACE_MAX}


@app.route("/admin/blocks/new", methods=["GET", "POST"])
@admin_auth.require_admin
def admin_new_block():
    """
    Block one Slot on one date with a note: closing a Field, not selling it.

    A Slot that holds a confirmed Booking is refused, naming that Booking, so
    the Admin cancels it first rather than the Block hiding a Guest's claim.
    """
    connection = request_db.get_connection()
    day = _block_default_date()
    form = _block_form_defaults(connection, day)
    message = None
    status = 200

    if request.method == "POST":
        form = request.form.to_dict()
        try:
            saved = blocks.create(connection, form)
        except blocks.BlockRejected as rejected:
            message = rejected.message
            status = 422
        else:
            return redirect(
                url_for(
                    "admin_grid_page",
                    date=saved["block_date"].isoformat(),
                    blocked="1",
                )
            )

    return (
        render_template(
            "admin/block.html",
            park_name=park.PARK_NAME,
            opening_hours=park.opening_hours_label(),
            block=None,
            form=form,
            fields=_block_fields(connection, form),
            first_date=park.booking_window()[0],
            last_date=park.booking_window()[1],
            slot_hours=park.SLOT_START_HOURS,
            slot_label=park.slot_label,
            note_max=blocks.NOTE_MAX,
            message=message,
        ),
        status,
    )


@app.route("/admin/blocks/<int:block_id>/edit", methods=["GET", "POST"])
@admin_auth.require_admin
def admin_edit_block(block_id):
    """
    Correct a Block's Field, date, Slot or note without deleting and recreating.

    Moving a Block onto a Slot that already holds a Block or a confirmed
    Booking is refused and nothing changes.
    """
    connection = request_db.get_connection()
    record = tables.block_by_id(connection, block_id)
    if record is None:
        abort(404)

    form = {
        "field_id": str(record["field_id"]),
        "block_date": record["block_date"].isoformat(),
        "slot_start_hour": str(record["slot_start_hour"]),
        "note": record["note"] or "",
    }
    message = None
    status = 200

    if request.method == "POST":
        form = request.form.to_dict()
        try:
            record = blocks.update(connection, block_id, form)
        except blocks.BlockRejected as rejected:
            message = rejected.message
            status = 422
        else:
            return redirect(
                url_for(
                    "admin_grid_page",
                    date=record["block_date"].isoformat(),
                    blocked="1",
                )
            )

    return (
        render_template(
            "admin/block.html",
            park_name=park.PARK_NAME,
            opening_hours=park.opening_hours_label(),
            block=record,
            form=form,
            fields=_block_fields(connection, form),
            first_date=park.booking_window()[0],
            last_date=park.booking_window()[1],
            slot_hours=park.SLOT_START_HOURS,
            slot_label=park.slot_label,
            note_max=blocks.NOTE_MAX,
            message=message,
        ),
        status,
    )


@app.route("/admin/blocks/<int:block_id>/delete", methods=["GET", "POST"])
@admin_auth.require_admin
def admin_delete_block(block_id):
    """Remove a Block, returning its Slot to availability with its Price."""
    connection = request_db.get_connection()
    record = tables.block_by_id(connection, block_id)
    if record is None:
        abort(404)

    if request.method == "POST":
        blocks.remove(connection, block_id)
        return redirect(
            url_for(
                "admin_grid_page",
                date=record["block_date"].isoformat(),
                unblocked="1",
            )
        )

    return render_template(
        "admin/block_delete.html",
        park_name=park.PARK_NAME,
        opening_hours=park.opening_hours_label(),
        block=record,
        slot_label=park.slot_label,
    )


def _block_fields(connection, form):
    """
    The Field choices, plus the Block's own Field if it is now closed.

    A closed Field cannot gain a Block, but a Block already on it must still
    list its Field or the form would silently move it on save.
    """
    fields = tables.active_fields(connection)
    try:
        chosen = int(form.get("field_id"))
    except (TypeError, ValueError):
        return fields
    if any(field["id"] == chosen for field in fields):
        return fields
    stored = tables.field_by_id(connection, chosen)
    return fields + [stored] if stored is not None else fields


def _block_default_date():
    """The date a new Block form opens on, honouring a `date` hint if valid."""
    try:
        return park.parse_booking_date(request.args.get("date") or "")
    except park.InvalidBookingDate:
        return park.default_date()


def _block_form_defaults(connection, day):
    fields = tables.active_fields(connection)
    return {
        "field_id": str(fields[0]["id"]) if fields else "",
        "block_date": day.isoformat(),
        "slot_start_hour": str(park.SLOT_START_HOURS[0]),
        "note": "",
    }


def _is_admin_path(target):
    """Only same-site Admin paths are redirected to after an action."""
    return target == "/admin" or target.startswith("/admin/")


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
