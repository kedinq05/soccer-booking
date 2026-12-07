"""Park-wide constants: name, opening hours, the Slot grid and the booking window.

The Slot grid is a constant in the application, not configuration (ADR 0003).
"""

import datetime

PARK_NAME = "Riverside Park"

OPENS_HOUR = 8
CLOSES_HOUR = 22
SLOT_LENGTH_HOURS = 2
SLOT_START_HOURS = (8, 10, 12, 14, 16, 18, 20)

BOOKING_WINDOW_DAYS = 30


class InvalidBookingDate(ValueError):
    """The date is malformed or outside today through thirty days ahead."""


def opening_hours_label():
    return f"{OPENS_HOUR:02d}:00–{CLOSES_HOUR:02d}:00"


def slot_label(start_hour):
    return f"{start_hour:02d}:00–{start_hour + SLOT_LENGTH_HOURS:02d}:00"


def slot_start(day, start_hour):
    """The moment a Slot begins on a date."""
    return datetime.datetime.combine(day, datetime.time(start_hour))


def booking_window(day=None):
    """First and last bookable dates: today through thirty days ahead."""
    first = day or datetime.date.today()
    return first, first + datetime.timedelta(days=BOOKING_WINDOW_DAYS)


def default_date(day=None):
    """The date the grid opens on: tomorrow."""
    return (day or datetime.date.today()) + datetime.timedelta(days=1)


def parse_booking_date(raw, day=None):
    """
    Read a YYYY-MM-DD date from the picker.

    Raises InvalidBookingDate rather than clamping, so a guest who asks for a
    date the park does not take is told so.
    """
    try:
        parsed = datetime.datetime.strptime(raw, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        raise InvalidBookingDate(f"{raw!r} is not a date") from None

    first, last = booking_window(day)
    if not first <= parsed <= last:
        raise InvalidBookingDate(
            f"{parsed.isoformat()} is outside {first.isoformat()} "
            f"through {last.isoformat()}"
        )
    return parsed
