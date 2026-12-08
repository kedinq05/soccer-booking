"""Validation and persistence for a Guest's Booking.

The Confirmation code is six random digits, unique across Bookings, retried on
collision. The Price is quoted once, from the band's rate at the moment of
Booking, and stored on the row so a later rate change cannot alter it.
"""

import datetime
import re
import secrets

import pymysql

from app import bands, park, tables

NAME_MAX = 120
PHONE_MAX = 32
EMAIL_MAX = 254
NOTES_MAX = 500
REASON_MAX = 255

# A phone the desk can dial and recognise on caller ID: digits with the usual
# separators, optionally leading +, between 7 and 15 digits.
_PHONE_ALLOWED = re.compile(r"^\+?[0-9 ().\-]+$")
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

DUPLICATE_ENTRY = 1062


class BookingRejected(ValueError):
    """A Guest's submission cannot be accepted. Carries a field-keyed message."""

    def __init__(self, errors):
        self.errors = errors
        super().__init__("; ".join(errors.values()))


class SlotTaken(Exception):
    """Another Guest confirmed this Slot between the form and the submission."""


class CancellationRejected(ValueError):
    """An Admin's Cancellation cannot be accepted. Carries one message."""

    def __init__(self, message):
        self.message = message
        super().__init__(message)


class AlreadyCancelled(Exception):
    """The Booking was already cancelled; nothing was written."""


def normalise_phone(raw):
    """Keep the Guest's formatting but tidy the whitespace."""
    return " ".join((raw or "").split())


def phone_digits(raw):
    """Just the digits of a phone number, so a search can ignore its punctuation."""
    return "".join(character for character in (raw or "") if character.isdigit())


def validate_contact(form, label="your"):
    """
    Check the name, phone and email a Booking carries.

    Shared by the Guest's form and the Admin's contact-details edit, so both
    reject the same input. Returns the values to write and a message per bad
    field; `label` names the owner in the name message.
    """
    errors = {}

    name = (form.get("guest_name") or "").strip()
    if not name:
        errors["guest_name"] = f"Please enter {label} name."
    elif len(name) > NAME_MAX:
        errors["guest_name"] = f"Name must be {NAME_MAX} characters or fewer."

    phone = normalise_phone(form.get("guest_phone"))
    if not phone:
        errors["guest_phone"] = "Please enter a phone number the park can ring."
    elif not _PHONE_ALLOWED.match(phone):
        errors["guest_phone"] = (
            "Phone numbers may contain digits, spaces, brackets, dots, a dash "
            "and a leading +."
        )
    elif not 7 <= len(phone_digits(phone)) <= 15:
        errors["guest_phone"] = "Please enter a phone number of 7 to 15 digits."

    email = (form.get("guest_email") or "").strip() or None
    if email and (len(email) > EMAIL_MAX or not _EMAIL.match(email)):
        errors["guest_email"] = "Please enter an email address like name@example.com."

    return (
        {"guest_name": name, "guest_phone": phone, "guest_email": email},
        errors,
    )


def validate_submission(connection, form, now=None):
    """
    Check a submitted Booking and return the values to write.

    Raises BookingRejected with a message per bad field. Every rule the PRD
    names is enforced here, server-side, so a Guest never sees a 500.
    """
    now = now or datetime.datetime.now()
    contact, errors = validate_contact(form)

    notes = (form.get("guest_notes") or "").strip() or None
    if notes and len(notes) > NOTES_MAX:
        errors["guest_notes"] = f"Notes must be {NOTES_MAX} characters or fewer."

    day = None
    try:
        day = park.parse_booking_date(form.get("booking_date"))
    except park.InvalidBookingDate:
        first, last = park.booking_window()
        errors["booking_date"] = (
            f"Bookings are taken for {first.isoformat()} through "
            f"{last.isoformat()} only."
        )

    field = None
    try:
        field_id = int(form.get("field_id"))
    except (TypeError, ValueError):
        field_id = None
    if field_id is None:
        errors["field_id"] = "Please choose a Field."
    else:
        field = tables.field_by_id(connection, field_id)
        if field is None:
            errors["field_id"] = "That Field does not exist."
        elif not field["active"]:
            errors["field_id"] = "That Field is closed and cannot be booked."

    start_hour = None
    try:
        start_hour = int(form.get("slot_start_hour"))
    except (TypeError, ValueError):
        start_hour = None
    if start_hour not in park.SLOT_START_HOURS:
        errors["slot_start_hour"] = "Please choose a Slot."

    if day and start_hour is not None:
        if park.slot_start(day, start_hour) <= now:
            errors["slot_start_hour"] = "That Slot has already started. Pick another."
        elif field is not None and field["active"]:
            if (field_id, start_hour) in tables.blocked_slots_on(connection, day):
                errors["slot_start_hour"] = (
                    "The park has closed that Slot for maintenance, so it is "
                    "unavailable. Pick another."
                )
            elif (field_id, start_hour) in tables.confirmed_slots_on(connection, day):
                errors["slot_start_hour"] = (
                    "That Slot was just taken, please pick another."
                )

    if errors:
        raise BookingRejected(errors)

    price = tables.rates_by_band(connection)[bands.band_for(day, start_hour)]
    return {
        "field": field,
        "booking_date": day,
        "slot_start_hour": start_hour,
        "guest_name": contact["guest_name"],
        "guest_phone": contact["guest_phone"],
        "guest_email": contact["guest_email"],
        "guest_notes": notes,
        "price": price,
    }


def update_contact(connection, booking_id, form):
    """
    Correct a Booking's Guest name, phone or email, touching nothing else.

    The UPDATE names only the three contact columns, so the Field, date and
    Slot of the Booking cannot move. Raises BookingRejected with a message per
    bad field; nothing is written unless every field is accepted.
    """
    contact, errors = validate_contact(form)
    if errors:
        raise BookingRejected(errors)

    tables.update_booking_contact(connection, booking_id, contact)
    return tables.booking_by_id(connection, booking_id)


def cancel(connection, booking_id, form, now=None):
    """
    Cancel a confirmed Booking with the reason the Admin gave.

    The row is never deleted: it keeps its Guest, Price and Confirmation code,
    so staff can explain later why the Slot was released. Raises
    CancellationRejected when the reason is missing and AlreadyCancelled when
    the Booking has already been released, so one reason is all that is ever
    recorded.
    """
    record = tables.booking_by_id(connection, booking_id)
    if record is None:
        raise LookupError("no such Booking")

    if record["status"] == "cancelled":
        raise AlreadyCancelled()

    reason = " ".join((form.get("cancellation_reason") or "").split())
    if not reason:
        raise CancellationRejected("Please give the reason for the Cancellation.")
    if len(reason) > REASON_MAX:
        raise CancellationRejected(
            f"The reason must be {REASON_MAX} characters or fewer."
        )

    when = now or datetime.datetime.now().replace(microsecond=0)
    if not tables.cancel_booking(connection, booking_id, reason, when):
        # Another Admin released it between the read and the write.
        raise AlreadyCancelled()
    return tables.booking_by_id(connection, booking_id)


def create_booking(connection, values):
    """
    Insert a confirmed Booking, retrying only the Confirmation code collision.

    A duplicate Slot means another Guest won the race; the database decides and
    this raises SlotTaken so the view can say so plainly.
    """
    for _ in range(20):
        code = f"{secrets.randbelow(1_000_000):06d}"
        try:
            tables.insert_booking(
                connection,
                field_id=values["field"]["id"],
                booking_date=values["booking_date"],
                slot_start_hour=values["slot_start_hour"],
                guest_name=values["guest_name"],
                guest_phone=values["guest_phone"],
                guest_email=values["guest_email"],
                guest_notes=values["guest_notes"],
                price=values["price"],
                confirmation_code=code,
                access_token=secrets.token_hex(16),
            )
        except pymysql.err.IntegrityError as error:
            key = _duplicate_key(error)
            if key == "uq_bookings_confirmation_code":
                continue
            if key == "uq_bookings_slot":
                raise SlotTaken() from None
            raise
        return tables.booking_by_confirmation_code(connection, code)

    raise RuntimeError("could not allocate a unique Confirmation code")


def _duplicate_key(error):
    message = str(error)
    if "uq_bookings_confirmation_code" in message:
        return "uq_bookings_confirmation_code"
    if "uq_bookings_slot" in message:
        return "uq_bookings_slot"
    if "uq_bookings_access_token" in message:
        return "uq_bookings_access_token"
    return None


def eligible_quote(connection, day, field_id, start_hour, now=None):
    """
    The Slot as offered on the form: its Field and Price, or None when the Slot
    is not available for Booking at all.
    """
    now = now or datetime.datetime.now()
    field = tables.field_by_id(connection, field_id)
    if field is None or not field["active"]:
        return None
    if start_hour not in park.SLOT_START_HOURS:
        return None
    if park.slot_start(day, start_hour) <= now:
        return None
    if (field_id, start_hour) in tables.blocked_slots_on(connection, day):
        return None
    if (field_id, start_hour) in tables.confirmed_slots_on(connection, day):
        return None
    price = tables.rates_by_band(connection)[bands.band_for(day, start_hour)]
    return {"field": field, "price": price}
