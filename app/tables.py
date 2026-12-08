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


BLOCK_COLUMNS = (
    "k.id, k.field_id, k.block_date, k.slot_start_hour, k.note, k.created_at, "
    "f.name AS field_name"
)

_BLOCK_SELECT = (
    "SELECT " + BLOCK_COLUMNS + " FROM blocks k "
    "INNER JOIN fields f ON f.id = k.field_id "
)


def blocks_on(connection, day):
    """Every Block for a date, with its Field name, in grid order."""
    return db.fetch_all(
        connection,
        _BLOCK_SELECT
        + "WHERE k.block_date = %s ORDER BY f.name, k.slot_start_hour, k.id",
        (day,),
    )


def block_by_id(connection, block_id):
    return db.fetch_one(
        connection, _BLOCK_SELECT + "WHERE k.id = %s", (block_id,)
    )


def block_at(connection, field_id, day, start_hour):
    """The Block on one Slot, or None when the Slot is not Blocked."""
    return db.fetch_one(
        connection,
        _BLOCK_SELECT
        + "WHERE k.field_id = %s AND k.block_date = %s AND k.slot_start_hour = %s",
        (field_id, day, start_hour),
    )


def insert_block(connection, **values):
    """Write one Block and return its id."""
    db.execute(
        connection,
        "INSERT INTO blocks (field_id, block_date, slot_start_hour, note) "
        "VALUES (%s, %s, %s, %s)",
        (
            values["field_id"],
            values["block_date"],
            values["slot_start_hour"],
            values["note"],
        ),
    )
    with connection.cursor() as cursor:
        cursor.execute("SELECT LAST_INSERT_ID() AS id")
        return cursor.fetchone()[0]


def update_block(connection, block_id, **values):
    """Move a Block's Field, date and Slot, and replace its note."""
    return db.execute(
        connection,
        "UPDATE blocks SET field_id = %s, block_date = %s, "
        "slot_start_hour = %s, note = %s WHERE id = %s",
        (
            values["field_id"],
            values["block_date"],
            values["slot_start_hour"],
            values["note"],
            block_id,
        ),
    )


def delete_block(connection, block_id):
    return db.execute(connection, "DELETE FROM blocks WHERE id = %s", (block_id,))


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


def all_fields(connection):
    """Every Field, inactive ones included, for the Admin's list."""
    return db.fetch_all(
        connection,
        "SELECT id, name, surface, active FROM fields ORDER BY id",
    )


def field_by_name(connection, name):
    return db.fetch_one(
        connection,
        "SELECT id, name, surface, active FROM fields WHERE name = %s",
        (name,),
    )


def field_references(connection, field_id):
    """How many Bookings and Blocks still point at a Field."""
    row = db.fetch_one(
        connection,
        "SELECT (SELECT COUNT(*) FROM bookings WHERE field_id = %s) AS bookings, "
        "(SELECT COUNT(*) FROM blocks WHERE field_id = %s) AS blocks",
        (field_id, field_id),
    )
    return {"bookings": row["bookings"], "blocks": row["blocks"]}


def insert_field(connection, **values):
    """Write one Field and return its id."""
    db.execute(
        connection,
        "INSERT INTO fields (name, surface, active) VALUES (%s, %s, %s)",
        (values["name"], values["surface"], values["active"]),
    )
    with connection.cursor() as cursor:
        cursor.execute("SELECT LAST_INSERT_ID() AS id")
        return cursor.fetchone()[0]


def update_field(connection, field_id, **values):
    """Write a Field's name, surface and active flag."""
    return db.execute(
        connection,
        "UPDATE fields SET name = %s, surface = %s, active = %s WHERE id = %s",
        (values["name"], values["surface"], values["active"], field_id),
    )


def delete_field(connection, field_id):
    """Delete a Field; ON DELETE RESTRICT refuses one its children still use."""
    return db.execute(connection, "DELETE FROM fields WHERE id = %s", (field_id,))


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


def confirmed_booking_at(connection, field_id, day, start_hour):
    """The confirmed Booking on one Slot, or None when the Slot is free."""
    return db.fetch_one(
        connection,
        _BOOKING_SELECT
        + "WHERE b.field_id = %s AND b.booking_date = %s "
        "AND b.slot_start_hour = %s AND b.status = 'confirmed'",
        (field_id, day, start_hour),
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
