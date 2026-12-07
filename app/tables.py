"""Thin per-table query helpers. Plain SQL; db/schema.sql is the source of truth."""

from app import db


def active_fields(connection):
    """The Fields the grid shows, in a stable order."""
    return db.fetch_all(
        connection,
        "SELECT id, name, surface FROM fields WHERE active = 1 ORDER BY id",
    )


def rates_by_band(connection):
    """Every Rate band's Price, keyed by band."""
    rows = db.fetch_all(connection, "SELECT band, price FROM rates")
    return {row["band"]: row["price"] for row in rows}


def confirmed_slots_on(connection, day):
    """Confirmed Bookings for a date, keyed by (field_id, slot_start_hour)."""
    rows = db.fetch_all(
        connection,
        "SELECT field_id, slot_start_hour FROM bookings "
        "WHERE booking_date = %s AND status = 'confirmed'",
        (day,),
    )
    return {(row["field_id"], row["slot_start_hour"]) for row in rows}


def blocked_slots_on(connection, day):
    """Blocks for a date, keyed by (field_id, slot_start_hour)."""
    rows = db.fetch_all(
        connection,
        "SELECT field_id, slot_start_hour, note FROM blocks WHERE block_date = %s",
        (day,),
    )
    return {
        (row["field_id"], row["slot_start_hour"]): row["note"] for row in rows
    }
