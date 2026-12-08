"""Validation and persistence for the Park's Fields.

A Field's history is never deleted by closing it: clearing the active flag
stops it appearing on either grid while its Bookings and Blocks stay put. A
DELETE is only allowed for a Field nothing refers to, and the database's
ON DELETE RESTRICT foreign keys are the guarantee of that.
"""

import pymysql

from app import tables

NAME_MAX = 80
SURFACE_MAX = 40

# MySQL's error code for a delete blocked by a foreign key.
ROW_IS_REFERENCED = 1451


class FieldRejected(ValueError):
    """A Field cannot be saved. Carries a message per bad field."""

    def __init__(self, errors):
        self.errors = errors
        super().__init__("; ".join(errors.values()))


class FieldInUse(Exception):
    """A Field cannot be deleted because Bookings or Blocks still use it."""

    def __init__(self, message):
        self.message = message
        super().__init__(message)


def validate_form(form, field_id=None):
    """
    Check a Field's name, surface and active flag, and return the values to write.

    The active flag is a checkbox, so an absent value means inactive. Returns a
    name, surface and 0/1 active; raises FieldRejected with a message per bad
    field. Uniqueness of the name is checked by the caller, which has the
    connection.
    """
    errors = {}

    name = " ".join((form.get("name") or "").split())
    if not name:
        errors["name"] = "Please enter a Field name."
    elif len(name) > NAME_MAX:
        errors["name"] = f"Field name must be {NAME_MAX} characters or fewer."

    surface = " ".join((form.get("surface") or "").split())
    if not surface:
        errors["surface"] = "Please enter the Field's surface."
    elif len(surface) > SURFACE_MAX:
        errors["surface"] = f"Surface must be {SURFACE_MAX} characters or fewer."

    if errors:
        raise FieldRejected(errors)

    return {"name": name, "surface": surface, "active": 1 if form.get("active") else 0}


def create(connection, form):
    """Write one Field and return the stored row."""
    values = validate_form(form)
    _reject_duplicate_name(connection, values["name"])
    try:
        field_id = tables.insert_field(connection, **values)
    except pymysql.err.IntegrityError:
        raise FieldRejected(
            {"name": "A Field with that name already exists."}
        ) from None
    return tables.field_by_id(connection, field_id)


def update(connection, field_id, form):
    """Correct a Field's name, surface and active flag, touching nothing else."""
    record = tables.field_by_id(connection, field_id)
    if record is None:
        raise LookupError("no such Field")

    values = validate_form(form, field_id=field_id)
    _reject_duplicate_name(connection, values["name"], field_id=field_id)
    try:
        tables.update_field(connection, field_id, **values)
    except pymysql.err.IntegrityError:
        raise FieldRejected(
            {"name": "A Field with that name already exists."}
        ) from None
    return tables.field_by_id(connection, field_id)


def _reject_duplicate_name(connection, name, field_id=None):
    """Refuse a name another Field already uses, so the message is not a 500."""
    other = tables.field_by_name(connection, name)
    if other is not None and other["id"] != field_id:
        raise FieldRejected({"name": "A Field with that name already exists."})


def remove(connection, field_id):
    """
    Delete a Field nothing refers to, or explain what still does.

    The counts name the Bookings and Blocks in the message; the DELETE is still
    the real check, so a row added between the count and the delete is caught
    by ON DELETE RESTRICT rather than silently rejected.
    """
    record = tables.field_by_id(connection, field_id)
    if record is None:
        raise LookupError("no such Field")

    counts = tables.field_references(connection, field_id)
    try:
        tables.delete_field(connection, field_id)
    except pymysql.err.IntegrityError as error:
        if error.args and error.args[0] == ROW_IS_REFERENCED:
            raise FieldInUse(reference_message(record["name"], counts)) from None
        raise

    return record


def reference_message(field_name, counts):
    """Why a Field cannot be deleted, naming what holds it."""
    parts = []
    if counts["bookings"]:
        parts.append(f"{counts['bookings']} Booking(s)")
    if counts["blocks"]:
        parts.append(f"{counts['blocks']} Block(s)")
    held = " and ".join(parts)
    return (
        f"{field_name} still has {held}, so it cannot be deleted. Clear its "
        "active flag to close it to new Bookings and keep its history."
    )
