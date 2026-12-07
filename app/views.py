# -*- encoding: utf-8 -*-
"""
Guest pages.
"""

from flask import render_template, request

from app import app, availability, park, request_db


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


@app.route("/about")
def about():
    return render_template("about.html")
