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


def booking_by_id(connection, booking_id):
    return db.fetch_one(
        connection, _BOOKING_SELECT + "WHERE b.id = %s", (booking_id,)
    )


def bookings_on(connection, day):
    """
    Every Booking for a date, cancelled ones included, with its Field name.

    One statement: the Field name comes from an INNER JOIN to `fields`, not a
    per-row lookup, so a Booking can never be listed without its Field.
    """
    return db.fetch_all(
        connection,
        _BOOKING_SELECT
        + "WHERE b.booking_date = %s "
        "ORDER BY f.name, b.slot_start_hour, b.id",
        (day,),
    )


def bookings_by_phone(connection, digits):
    """
    Bookings whose phone number contains `digits`, ignoring punctuation.

    The phone is stored as the Guest typed it, so both the stored value and
    the search are reduced to digits before comparing: spaces, dashes, dots,
    brackets and a leading + cannot stop a match. A number typed with a leading
    1 for the country code is retried without it, since the Booking stores the
    national number.
    """
    rows = db.fetch_all(
        connection,
        _BOOKING_SELECT
        + "WHERE REGEXP_REPLACE(b.guest_phone, '[^0-9]', '') LIKE %s "
        "ORDER BY b.booking_date, b.slot_start_hour, b.id",
        (f"%{digits}%",),
    )
    if not rows and len(digits) > 10 and digits.startswith("1"):
        rows = db.fetch_all(
            connection,
            _BOOKING_SELECT
            + "WHERE REGEXP_REPLACE(b.guest_phone, '[^0-9]', '') LIKE %s "
            "ORDER BY b.booking_date, b.slot_start_hour, b.id",
            (f"%{digits[1:]}%",),
        )
    return rows


def update_booking_contact(connection, booking_id, contact):
    """Write only a Booking's Guest name, phone and email."""
    return db.execute(
        connection,
        "UPDATE bookings SET guest_name = %s, guest_phone = %s, "
        "guest_email = %s WHERE id = %s",
        (
            contact["guest_name"],
            contact["guest_phone"],
            contact["guest_email"],
            booking_id,
        ),
    )


def cancel_booking(connection, booking_id, reason, when):
    """
    Release a confirmed Booking, keeping every other column as it was.

    The status test lives in the WHERE clause, so two Admins cancelling the
    same Booking at once cannot both record a reason: the second matches no
    row and gets 0 back.
    """
    return db.execute(
        connection,
        "UPDATE bookings SET status = 'cancelled', cancellation_reason = %s, "
        "cancelled_at = %s WHERE id = %s AND status = 'confirmed'",
        (reason, when, booking_id),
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
