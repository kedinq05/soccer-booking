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


BOOKING_COLUMNS = (
    "b.id, b.field_id, b.booking_date, b.slot_start_hour, b.guest_name, "
    "b.guest_phone, b.guest_email, b.guest_notes, b.price, "
    "b.confirmation_code, b.access_token, b.status, "
    "b.cancellation_reason, b.cancelled_at, b.created_at, "
    "f.name AS field_name, f.surface AS field_surface"
)

_BOOKING_SELECT = (
    "SELECT " + BOOKING_COLUMNS + " FROM bookings b "
    "INNER JOIN fields f ON f.id = b.field_id "
)


def field_by_id(connection, field_id):
    return db.fetch_one(
        connection,
        "SELECT id, name, surface, active FROM fields WHERE id = %s",
        (field_id,),
    )


def booking_by_token(connection, token):
    """A Booking joined to its Field name, addressed by its access_token."""
    return db.fetch_one(
        connection, _BOOKING_SELECT + "WHERE b.access_token = %s", (token,)
    )


def booking_by_confirmation_code(connection, code):
    return db.fetch_one(
        connection, _BOOKING_SELECT + "WHERE b.confirmation_code = %s", (code,)
    )


def insert_booking(connection, **values):
    """Write one confirmed Booking and return its id."""
    db.execute(
        connection,
        "INSERT INTO bookings (field_id, booking_date, slot_start_hour, "
        "guest_name, guest_phone, guest_email, guest_notes, price, "
        "confirmation_code, access_token, status) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'confirmed')",
        (
            values["field_id"],
            values["booking_date"],
            values["slot_start_hour"],
            values["guest_name"],
            values["guest_phone"],
            values["guest_email"],
            values["guest_notes"],
            values["price"],
            values["confirmation_code"],
            values["access_token"],
        ),
    )
    with connection.cursor() as cursor:
        cursor.execute("SELECT LAST_INSERT_ID() AS id")
        return cursor.fetchone()[0]
