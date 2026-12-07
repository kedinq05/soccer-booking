"""The fixed Slot grid, park identity and the booking date window."""

import datetime

import pytest

from app import park


def test_seven_two_hour_slots_from_eight_to_twenty_two():
    assert park.SLOT_START_HOURS == (8, 10, 12, 14, 16, 18, 20)
    labels = [park.slot_label(hour) for hour in park.SLOT_START_HOURS]
    assert labels == [
        "08:00–10:00", "10:00–12:00", "12:00–14:00", "14:00–16:00",
        "16:00–18:00", "18:00–20:00", "20:00–22:00",
    ]


def test_the_page_names_the_park_and_its_opening_hours():
    assert park.PARK_NAME
    assert park.opening_hours_label() == "08:00–22:00"


def test_the_default_date_is_tomorrow():
    today = datetime.date(2026, 3, 9)
    assert park.default_date(today) == datetime.date(2026, 3, 10)


def test_the_window_is_today_through_thirty_days_ahead():
    today = datetime.date(2026, 3, 9)
    first, last = park.booking_window(today)
    assert first == today
    assert last == datetime.date(2026, 4, 8)
    assert (last - first).days == 30


def test_today_is_bookable():
    today = datetime.date(2026, 3, 9)
    assert park.parse_booking_date("2026-03-09", today) == today


def test_the_last_day_of_the_window_is_bookable():
    today = datetime.date(2026, 3, 9)
    assert park.parse_booking_date("2026-04-08", today) == datetime.date(2026, 4, 8)


@pytest.mark.parametrize(
    "raw", ["2026-03-08", "2026-04-09", "2027-01-01", "05/03/2026", "", "nonsense"]
)
def test_dates_outside_the_window_are_rejected_not_clamped(raw):
    with pytest.raises(park.InvalidBookingDate):
        park.parse_booking_date(raw, datetime.date(2026, 3, 9))


def test_missing_date_is_rejected():
    with pytest.raises(park.InvalidBookingDate):
        park.parse_booking_date(None, datetime.date(2026, 3, 9))
