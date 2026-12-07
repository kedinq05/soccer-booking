# -*- encoding: utf-8 -*-
"""
Guest pages: the availability grid, the booking form, and the confirmation.

The booking form's submission is POST /book/{date}/{field}/{slot} — the
Field is a public, stable identifier and belongs there — which keeps the
handler able to validate everything from the form body plus the URL.
"""

from flask import abort, redirect, render_template, request, url_for

from app import app, availability, bands, booking, park, request_db, tables


@app.route("/")
def index():
    """The availability grid for a date, landing on tomorrow."""
    requested = request.args.get("date")
    day = park.default_date()
    error = None

    if requested:
        try:
            day = park.parse_booking_date(requested)
        except park.InvalidBookingDate:
            error = (
                f"{requested} is not a date the park takes bookings for. "
                "Choose a date from today through "
                f"{park.booking_window()[1].isoformat()}."
            )
            day = park.default_date()

    grid = availability.build_grid(request_db.get_connection(), day)

    return render_template(
        "index.html",
        grid=grid,
        selected_date=day,
        error=error,
        park_name=park.PARK_NAME,
        opening_hours=park.opening_hours_label(),
        first_date=park.booking_window()[0],
        last_date=park.booking_window()[1],
        status=availability,
    )


@app.route("/book")
def book():
    """The booking form for a chosen Field, date and Slot, showing the Price."""
    try:
        day = park.parse_booking_date(request.args.get("date") or "")
        field_id = int(request.args.get("field", ""))
        start_hour = int(request.args.get("slot", ""))
    except (park.InvalidBookingDate, TypeError, ValueError):
        return redirect(url_for("index"))

    quote = booking.eligible_quote(
        request_db.get_connection(), day, field_id, start_hour
    )
    if quote is None:
        return redirect(url_for("index", date=day.isoformat()))

    return _render_form(
        connection=request_db.get_connection(),
        day=day,
        field=quote["field"],
        start_hour=start_hour,
        form={},
        errors={},
    )


@app.route("/book", methods=["POST"])
def submit_booking():
    """Write the Booking, or re-show the form with a message to act on."""
    connection = request_db.get_connection()
    submitted = request.form.to_dict()

    try:
        values = booking.validate_submission(connection, submitted)
    except booking.BookingRejected as rejected:
        return _render_form(
            connection=connection,
            day=_submitted_date_or_default(submitted),
            field=_submitted_field(connection, submitted),
            start_hour=_submitted_hour(submitted),
            form=submitted,
            errors=rejected.errors,
            status=422,
        )

    try:
        saved = booking.create_booking(connection, values)
    except booking.SlotTaken:
        return _render_form(
            connection=connection,
            day=values["booking_date"],
            field=values["field"],
            start_hour=values["slot_start_hour"],
            form=submitted,
            errors={
                "slot_start_hour": "That Slot was just taken, please pick another."
            },
            status=409,
        )

    return redirect(url_for("confirmation", token=saved["access_token"]))


@app.route("/bookings/<token>")
def confirmation(token):
    """The printable confirmation, addressed only by the Booking's access_token."""
    record = None
    if len(token) == 32:
        record = tables.booking_by_token(request_db.get_connection(), token)
    if record is None:
        abort(404)

    return render_template(
        "confirmation.html",
        park_name=park.PARK_NAME,
        opening_hours=park.opening_hours_label(),
        booking=record,
        booking_date=record["booking_date"],
        slot_label=park.slot_label(record["slot_start_hour"]),
    )


@app.route("/about")
def about():
    return render_template("about.html")


def _render_form(connection, day, field, start_hour, form, errors, status=200):
    """Render the form, keeping the Guest's input and the Price they were shown."""
    valid_hour = start_hour in park.SLOT_START_HOURS
    price = None
    if field is not None and valid_hour:
        price = tables.rates_by_band(connection)[bands.band_for(day, start_hour)]

    body = render_template(
        "book.html",
        park_name=park.PARK_NAME,
        opening_hours=park.opening_hours_label(),
        field=field,
        price=price,
        booking_date=day,
        start_hour=start_hour,
        slot_label=park.slot_label(start_hour) if valid_hour else None,
        form=form,
        errors=errors,
        limits={
            "name": booking.NAME_MAX,
            "phone": booking.PHONE_MAX,
            "email": booking.EMAIL_MAX,
            "notes": booking.NOTES_MAX,
        },
    )
    return body, status


def _submitted_hour(form):
    try:
        return int(form.get("slot_start_hour"))
    except (TypeError, ValueError):
        return None


def _submitted_date_or_default(form):
    try:
        return park.parse_booking_date(form.get("booking_date"))
    except park.InvalidBookingDate:
        return park.default_date()


def _submitted_field(connection, form):
    try:
        field_id = int(form.get("field_id"))
    except (TypeError, ValueError):
        return None
    return tables.field_by_id(connection, field_id)
