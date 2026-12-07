"""
Seed tests: db/seed.sql is loaded into the test schema with the database name
overridden, then the four Fields, four rates and relative demo dates are
asserted. Nothing here touches soccer_booking.
"""

import datetime
import re

import pytest

from app import db


@pytest.fixture
def seeded(connection, test_schema_name):
    # conftest's known_state has already seeded Fields and rates; seed.sql
    # inserts its own, so clear them first or uq_fields_name rejects the run.
    db.execute(connection, "SET FOREIGN_KEY_CHECKS = 0")
    db.execute(connection, "TRUNCATE TABLE bookings")
    db.execute(connection, "TRUNCATE TABLE blocks")
    db.execute(connection, "TRUNCATE TABLE fields")
    db.execute(connection, "TRUNCATE TABLE rates")
    db.execute(connection, "SET FOREIGN_KEY_CHECKS = 1")

    with open(db.SEED_PATH, encoding="utf-8") as handle:
        sql = handle.read()
    sql = re.sub(r"\bsoccer_booking\b", test_schema_name, sql)
    db.run_script(connection, sql)
    return connection


def test_schema_can_be_applied_twice(connection, test_schema_name):
    db.apply_schema(connection, test_schema_name)
    db.apply_schema(connection, test_schema_name)
    rows = db.fetch_all(
        connection,
        "SELECT table_name AS name FROM information_schema.tables "
        "WHERE table_schema = DATABASE() AND table_type = 'BASE TABLE'",
    )
    assert {row["name"] for row in rows} == {
        "fields", "rates", "bookings", "blocks", "admin_login_attempts"
    }


def test_seed_inserts_four_fields(seeded):
    rows = db.fetch_all(seeded, "SELECT name, surface, active FROM fields")
    assert len(rows) == 4
    assert all(row["surface"] for row in rows)
    assert all(row["active"] for row in rows)


def test_seed_inserts_four_rates(seeded):
    rows = db.fetch_all(seeded, "SELECT band, price FROM rates")
    assert {row["band"]: row["price"] for row in rows} == {
        "discount": 40,
        "low": 60,
        "mid": 80,
        "high": 100,
    }


def test_seed_dates_are_relative_to_today(seeded):
    today = datetime.date.today()
    rows = db.fetch_all(
        seeded,
        "SELECT MIN(booking_date) AS first, MAX(booking_date) AS last FROM bookings",
    )
    assert rows[0]["first"] == today - datetime.timedelta(days=1)
    assert rows[0]["last"] <= today + datetime.timedelta(days=14)


def test_seed_bookings_are_all_in_the_legal_slot_grid(seeded):
    rows = db.fetch_all(seeded, "SELECT DISTINCT slot_start_hour FROM bookings")
    assert {row["slot_start_hour"] for row in rows} <= {8, 10, 12, 14, 16, 18, 20}


def test_seed_bookings_use_a_real_rate(seeded):
    rows = db.fetch_all(
        seeded,
        "SELECT b.price, b.booking_date FROM bookings b",
    )
    rates = {40, 60, 80, 100}
    assert rows
    assert all(row["price"] in rates for row in rows)


def test_seed_creates_a_cancellation(seeded):
    row = db.fetch_one(
        seeded,
        "SELECT cancellation_reason, cancelled_at FROM bookings "
        "WHERE status = 'cancelled' LIMIT 1",
    )
    assert row is not None
    assert row["cancellation_reason"]
    assert row["cancelled_at"] is not None


def test_seed_blocks_exist(seeded):
    rows = db.fetch_all(seeded, "SELECT note FROM blocks")
    assert rows
    assert all(row["note"] for row in rows)


def test_no_confirmed_booking_sits_in_a_blocked_slot(seeded):
    """A Slot cannot be both blocked and confirmed-booked in the demo."""
    rows = db.fetch_all(
        seeded,
        """
        SELECT b.id
          FROM bookings b
          JOIN blocks k
            ON k.field_id = b.field_id
           AND k.block_date = b.booking_date
           AND k.slot_start_hour = b.slot_start_hour
         WHERE b.status = 'confirmed'
        """,
    )
    assert list(rows) == []