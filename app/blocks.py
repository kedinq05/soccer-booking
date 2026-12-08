"""Validation and persistence for an Admin's Block on one Slot.

A Block shares a Booking's three-part key — Field, date, Slot start hour — and
carries a note saying why the Slot is closed. A Block never overrides a
confirmed Booking: the Admin must cancel that Booking first.
"""

import pymysql

from app import park, tables

NOTE_MAX = 255


class BlockRejected(ValueError):
    """A Block cannot be saved. Carries the message the Admin must read."""

    def __init__(self, message):
        self.message = message
        super().__init__(message)


def validate_form(connection, form, block_id=None):
    """
    Check a Block's Field, date, Slot and note, and return the values to write.

    `block_id` is the Block being edited, so its own row does not count as a
    duplicate. Raises BlockRejected when the note is missing, the Slot already
    holds a Block or a confirmed Booking, or the Field or date is not one the
    park takes.
    """
    note = " ".join((form.get("note") or "").split())
    if not note:
        raise BlockRejected("Please give the reason for the Block.")
    if len(note) > NOTE_MAX:
        raise BlockRejected(f"Note must be {NOTE_MAX} characters or fewer.")

    try:
        day = park.parse_booking_date(form.get("block_date"))
    except park.InvalidBookingDate:
        first, last = park.booking_window()
        raise BlockRejected(
            f"Choose a date from {first.isoformat()} through {last.isoformat()}."
        ) from None

    try:
        field_id = int(form.get("field_id"))
    except (TypeError, ValueError):
        field_id = None
    field = tables.field_by_id(connection, field_id)
    if field is None:
        raise BlockRejected("Please choose a Field.")
    if not field["active"]:
        # A closed Field may keep the Blocks already on it, but gains no new ones.
        current = tables.block_by_id(connection, block_id) if block_id else None
        if current is None or current["field_id"] != field["id"]:
            raise BlockRejected("That Field is closed, so it cannot be Blocked.")

    try:
        start_hour = int(form.get("slot_start_hour"))
    except (TypeError, ValueError):
        start_hour = None
    if start_hour not in park.SLOT_START_HOURS:
        raise BlockRejected("Please choose a Slot.")

    existing = tables.block_at(connection, field_id, day, start_hour)
    if existing is not None and existing["id"] != block_id:
        raise BlockRejected(
            "That Slot is already Blocked. Edit that Block instead."
        )

    held = tables.confirmed_booking_at(connection, field_id, day, start_hour)
    if held is not None:
        raise BlockRejected(
            "That Slot holds confirmed Booking "
            f"{held['confirmation_code']}. Cancel that Booking first, then "
            "Block the Slot."
        )

    return {
        "field_id": field["id"],
        "block_date": day,
        "slot_start_hour": start_hour,
        "note": note,
    }


def create(connection, form):
    """Write one Block and return the stored row."""
    values = validate_form(connection, form)
    try:
        block_id = tables.insert_block(connection, **values)
    except pymysql.err.IntegrityError as error:
        _raise_for_duplicate(error)
    return tables.block_by_id(connection, block_id)


def update(connection, block_id, form):
    """Correct a Block's Field, date, Slot and note, touching nothing else."""
    record = tables.block_by_id(connection, block_id)
    if record is None:
        raise LookupError("no such Block")

    values = validate_form(connection, form, block_id=block_id)
    try:
        tables.update_block(connection, block_id, **values)
    except pymysql.err.IntegrityError as error:
        _raise_for_duplicate(error)
    return tables.block_by_id(connection, block_id)


def _raise_for_duplicate(error):
    """
    Turn the unique-key collision into the Admin's message; re-raise anything else.

    The read-then-write check in validate_form can be beaten by another Admin,
    so the unique key is the real guarantee and its message is the same.
    """
    if "uq_blocks_slot" in str(error):
        raise BlockRejected(
            "That Slot is already Blocked. Edit that Block instead."
        ) from None
    raise error


def remove(connection, block_id):
    """Delete a Block, returning the Slot to availability."""
    if tables.delete_block(connection, block_id) == 0:
        raise LookupError("no such Block")
