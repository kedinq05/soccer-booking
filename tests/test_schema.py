"""
Schema tests: the database is the guard against double-booking and against a
Booking losing its Slot to Cancellation or the reverse.

These run against soccer_booking_test; conftest.py builds it from db/schema.sql
and truncates Bookings and Blocks before each test.
"""

import datetime
import uuid

import pymysql
import pytest

from app import db

SLOT_HOUR = 18


def insert_booking(
    connection,
    *,
    field_id=1,
    booking_date=None,
    slot_start_hour=SLOT_HOUR,
    status="confirmed",
    confirmation_code=None,
    access_token=None,
    price=100,
    guest_name="Test Guest",
    guest_phone="555-010-0000",
    guest_email=None,
    guest_notes=None,
    cancellation_reason=None,
    cancelled_at=None,
):
    booking_date = booking_date or datetime.date.today() + datetime.timedelta(days=1)
    confirmation_code = confirmation_code or f"{uuid.uuid4().int % 1000000:06d}"
    access_token = access_token or uuid.uuid4().hex

    db.execute(
        connection,
        """
        INSERT INTO bookings
            (field_id, booking_date, slot_start_hour, guest_name, guest_phone,
             guest_email, guest_notes, price, confirmation_code, access_token,
             status, cancellation_reason, cancelled_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (
            field_id, booking_date, slot_start_hour, guest_name, guest_phone,
            guest_email, guest_notes, price, confirmation_code, access_token,
            status, cancellation_reason, cancelled_at,
        ),
    )
    return db.fetch_one(
        connection,
        "SELECT * FROM bookings WHERE confirmation_code = %s",
        (confirmation_code,),
    )


def table_names(connection):
    rows = db.fetch_all(
        connection,
        "SELECT table_name AS name FROM information_schema.tables "
        "WHERE table_schema = DATABASE() AND table_type = 'BASE TABLE'",
    )
    return {row["name"] for row in rows}


def test_every_table_exists(connection):
    assert table_names(connection) == {
        "fields", "rates", "bookings", "blocks", "admin_login_attempts"
    }


def test_test_schema_is_not_the_development_schema(connection):
    assert db.fetch_one(connection, "SELECT DATABASE() AS name")["name"] == (
        "soccer_booking_test"
    )


def test_fields_requires_a_name(connection):
    with pytest.raises(pymysql.err.IntegrityError):
        db.execute(
            connection,
            "INSERT INTO fields (name, surface, active) VALUES (NULL, 'grass', 1)",
        )


def test_fields_has_surface_and_active(connection):
    columns = db.fetch_all(
        connection,
        "SELECT column_name AS name FROM information_schema.columns "
        "WHERE table_schema = DATABASE() AND table_name = 'fields'",
    )
    assert {"name", "surface", "active"} <= {column["name"] for column in columns}


def test_bookings_carries_every_guest_and_admin_column(connection):
    columns = db.fetch_all(
        connection,
        "SELECT column_name AS name FROM information_schema.columns "
        "WHERE table_schema = DATABASE() AND table_name = 'bookings'",
    )
    expected = {
        "field_id", "booking_date", "slot_start_hour",
        "guest_name", "guest_phone", "guest_email", "guest_notes",
        "price", "confirmation_code", "access_token", "status",
        "cancellation_reason", "cancelled_at", "created_at", "confirmed_slot",
    }
    assert expected <= {column["name"] for column in columns}


def test_foreign_keys_are_table_level_and_restrict(connection):
    """ON DELETE RESTRICT on both child tables, declared as FOREIGN KEY clauses."""
    rows = db.fetch_all(
        connection,
        "SELECT table_name AS table_name, constraint_name AS constraint_name, "
        "delete_rule AS delete_rule, referenced_table_name AS parent "
        "FROM information_schema.referential_constraints "
        "WHERE constraint_schema = DATABASE()",
    )
    found = {row["table_name"]: row for row in rows}
    assert set(found) == {"bookings", "blocks"}
    for table in ("bookings", "blocks"):
        # MySQL treats RESTRICT and NO ACTION alike and may report either.
        assert found[table]["delete_rule"] in ("RESTRICT", "NO ACTION")
        assert found[table]["parent"] == "fields"


def test_second_confirmed_booking_for_a_slot_is_rejected(connection):
    insert_booking(connection)
    with pytest.raises(pymysql.err.IntegrityError):
        insert_booking(connection)


def test_cancelled_and_confirmed_booking_may_share_a_slot(connection):
    insert_booking(connection, status="cancelled")
    insert_booking(connection, status="confirmed")

    rows = db.fetch_all(
        connection,
        "SELECT status FROM bookings WHERE field_id = 1 "
        "AND booking_date = %s AND slot_start_hour = %s",
        (datetime.date.today() + datetime.timedelta(days=1), SLOT_HOUR),
    )
    assert sorted(row["status"] for row in rows) == ["cancelled", "confirmed"]


def test_any_number_of_cancelled_bookings_may_share_a_slot(connection):
    insert_booking(connection, status="cancelled")
    insert_booking(connection, status="cancelled")
    insert_booking(connection, status="cancelled")


def test_a_cancelled_booking_does_not_hold_the_slot(connection):
    insert_booking(connection, status="cancelled")
    insert_booking(connection, status="confirmed")
    with pytest.raises(pymysql.err.IntegrityError):
        insert_booking(connection, status="confirmed")


def test_cancelling_an_existing_booking_frees_the_slot(connection):
    """The UPDATE alone must relax the key: status moves, confirmed_slot clears."""
    row = insert_booking(connection, status="confirmed")
    assert row["confirmed_slot"] == 1

    db.execute(
        connection,
        "UPDATE bookings SET status = 'cancelled', cancellation_reason = 'Rang', "
        "cancelled_at = NOW() WHERE id = %s",
        (row["id"],),
    )

    after = db.fetch_one(
        connection, "SELECT status, confirmed_slot FROM bookings WHERE id = %s",
        (row["id"],),
    )
    assert after["status"] == "cancelled"
    assert after["confirmed_slot"] is None

    insert_booking(connection, status="confirmed")


def test_the_unique_key_permits_many_cancelled_and_one_confirmed_row(connection):
    for _ in range(3):
        insert_booking(connection, status="cancelled", cancellation_reason="Rang")
    insert_booking(connection, status="confirmed")

    with pytest.raises(pymysql.err.IntegrityError):
        insert_booking(connection, status="confirmed")


def test_confirmation_code_is_unique(connection):
    insert_booking(connection, confirmation_code="123456")
    with pytest.raises(pymysql.err.IntegrityError):
        insert_booking(connection, confirmation_code="123456", slot_start_hour=8)


def test_confirmation_code_must_be_six_digits(connection):
    with pytest.raises(pymysql.err.MySQLError):
        insert_booking(connection, confirmation_code="12ab56")


def test_access_token_is_unique(connection):
    insert_booking(connection, access_token="a" * 32)
    with pytest.raises(pymysql.err.IntegrityError):
        insert_booking(connection, access_token="a" * 32, slot_start_hour=8)


def test_deleting_a_field_with_a_booking_is_rejected(connection):
    insert_booking(connection)
    with pytest.raises(pymysql.err.IntegrityError):
        db.execute(connection, "DELETE FROM fields WHERE id = 1")


def test_deleting_a_field_with_a_block_is_rejected(connection):
    db.execute(connection, "INSERT INTO blocks (field_id, block_date, slot_start_hour)"
                           " VALUES (1, CURRENT_DATE, 8)")
    with pytest.raises(pymysql.err.IntegrityError):
        db.execute(connection, "DELETE FROM fields WHERE id = 1")


def test_a_slot_holds_at_most_one_block(connection):
    db.execute(connection, "INSERT INTO blocks (field_id, block_date, slot_start_hour)"
                           " VALUES (1, CURRENT_DATE, 8)")
    with pytest.raises(pymysql.err.IntegrityError):
        db.execute(connection, "INSERT INTO blocks (field_id, block_date, slot_start_hour)"
                               " VALUES (1, CURRENT_DATE, 8)")
