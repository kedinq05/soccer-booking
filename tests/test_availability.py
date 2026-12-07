"""The availability builder, called directly against a seeded test database.

No HTML is parsed here: each cell is asserted by its four possible states.
"""

import datetime

import pytest

from app import availability, bands, db, park


@pytest.fixture
def tomorrow():
    return park.default_date()


def add_booking(connection, field_id, day, start_hour, status="confirmed"):
    db.execute(
        connection,
        "INSERT INTO bookings (field_id, booking_date, slot_start_hour, "
        "guest_name, guest_phone, price, confirmation_code, access_token, status) "
        "VALUES (%s, %s, %s, 'Test Guest', '555-010-0000', 100, "
        "LPAD(FLOOR(RAND() * 1000000), 6, '0'), REPLACE(UUID(), '-', ''), %s)",
        (field_id, day, start_hour, status),
    )


def add_block(connection, field_id, day, start_hour, note="Resurfacing"):
    db.execute(
        connection,
        "INSERT INTO blocks (field_id, block_date, slot_start_hour, note) "
        "VALUES (%s, %s, %s, %s)",
        (field_id, day, start_hour, note),
    )


def cell_for(grid, field_id, start_hour):
    for slot in grid["slots"]:
        if slot["start_hour"] == start_hour:
            for cell in slot["cells"]:
                if cell["field_id"] == field_id:
                    return cell
    raise AssertionError(f"no cell for field {field_id} at {start_hour}")


def test_grid_has_seven_slots_and_one_column_per_active_field(connection, tomorrow):
    grid = availability.build_grid(connection, tomorrow)

    assert [field["name"] for field in grid["fields"]] == [
        "North Field", "South Field", "East Field", "West Field",
    ]
    assert [slot["start_hour"] for slot in grid["slots"]] == [
        8, 10, 12, 14, 16, 18, 20,
    ]
    assert [slot["label"] for slot in grid["slots"]][0] == "08:00–10:00"
    assert [slot["label"] for slot in grid["slots"]][-1] == "20:00–22:00"
    assert all(len(slot["cells"]) == 4 for slot in grid["slots"])


def test_inactive_fields_are_not_shown(connection, tomorrow):
    db.execute(connection, "UPDATE fields SET active = 0 WHERE id = 2")
    grid = availability.build_grid(connection, tomorrow)
    assert [field["id"] for field in grid["fields"]] == [1, 3, 4]


def test_available_cell_carries_the_price_of_its_band(connection, tomorrow):
    grid = availability.build_grid(connection, tomorrow)
    prices = {"discount": 40, "low": 60, "mid": 80, "high": 100}

    for slot in grid["slots"]:
        expected = prices[bands.band_for(tomorrow, slot["start_hour"])]
        for cell in slot["cells"]:
            assert cell["status"] == availability.AVAILABLE
            assert cell["price"] == expected


def test_confirmed_booking_reads_as_taken(connection, tomorrow):
    add_booking(connection, 1, tomorrow, 18)
    grid = availability.build_grid(connection, tomorrow)
    assert cell_for(grid, 1, 18)["status"] == availability.TAKEN


def test_a_cancelled_booking_leaves_its_slot_available(connection, tomorrow):
    add_booking(connection, 1, tomorrow, 18, status="cancelled")
    grid = availability.build_grid(connection, tomorrow)
    assert cell_for(grid, 1, 18)["status"] == availability.AVAILABLE


def test_a_block_reads_as_unavailable_and_is_distinguishable_from_taken(
    connection, tomorrow
):
    add_block(connection, 3, tomorrow, 12, note="Resurfacing")
    add_booking(connection, 1, tomorrow, 18)

    grid = availability.build_grid(connection, tomorrow)
    blocked = cell_for(grid, 3, 12)
    taken = cell_for(grid, 1, 18)

    assert blocked["status"] == availability.BLOCKED
    assert blocked["status"] != taken["status"]
    assert blocked["note"] == "Resurfacing"
    assert blocked["price"] is None


def test_a_slot_that_has_started_reads_as_past(connection):
    today = datetime.date.today()
    midday = datetime.datetime.combine(today, datetime.time(12, 30))

    grid = availability.build_grid(connection, today, now=midday)
    assert cell_for(grid, 1, 8)["status"] == availability.PAST
    assert cell_for(grid, 1, 10)["status"] == availability.PAST
    assert cell_for(grid, 1, 12)["status"] == availability.PAST
    assert cell_for(grid, 1, 14)["status"] == availability.AVAILABLE
    assert cell_for(grid, 1, 20)["status"] == availability.AVAILABLE


def test_a_past_slot_is_past_even_when_booked(connection):
    today = datetime.date.today()
    add_booking(connection, 1, today, 8)
    grid = availability.build_grid(
        connection, today, now=datetime.datetime.combine(today, datetime.time(9, 0))
    )
    assert cell_for(grid, 1, 8)["status"] == availability.PAST


def test_tomorrow_has_no_past_slots(connection, tomorrow):
    noon_today = datetime.datetime.combine(
        datetime.date.today(), datetime.time(12, 0)
    )
    grid = availability.build_grid(connection, tomorrow, now=noon_today)
    statuses = {cell["status"] for slot in grid["slots"] for cell in slot["cells"]}
    assert statuses == {availability.AVAILABLE}


def test_all_four_states_coexist_for_one_date(connection):
    today = datetime.date.today()
    add_booking(connection, 1, today, 20)
    add_block(connection, 2, today, 20)

    grid = availability.build_grid(
        connection, today, now=datetime.datetime.combine(today, datetime.time(9, 0))
    )

    assert cell_for(grid, 1, 8)["status"] == availability.PAST
    assert cell_for(grid, 3, 14)["status"] == availability.AVAILABLE
    assert cell_for(grid, 1, 20)["status"] == availability.TAKEN
    assert cell_for(grid, 2, 20)["status"] == availability.BLOCKED
