"""Blocks: create, edit, remove, and what a Guest sees.

The suite runs against the real test database, so every assertion is a row or a
page an Admin or a Guest could see: the Block stored, the grid that reads
"Blocked" rather than "Taken", the Slot back on sale after removal.
"""

import datetime

import pytest
from werkzeug.security import generate_password_hash

from app import app, config, db, park, tables

PASSWORD = "shared-park-password"
DAY = park.default_date()
FIELD_ID = 1
SLOT_HOUR = 16

_ADMIN_BLOCKED_BADGE = 'badge bg-warning text-dark">Blocked<'
_GUEST_UNAVAILABLE_BADGE = 'badge bg-warning text-dark">Unavailable<'
_TAKEN_BADGE = 'badge bg-secondary">Taken<'


@pytest.fixture
def client(monkeypatch):
    password_hash = generate_password_hash(PASSWORD)
    monkeypatch.setenv("ADMIN_PASSWORD_HASH", password_hash)
    monkeypatch.setenv("SESSION_SECRET", "test-only-session-secret")
    monkeypatch.setattr(config, "ADMIN_PASSWORD_HASH", password_hash)
    app.config.update(
        TESTING=True,
        ADMIN_SESSION_IDLE_MINUTES=30,
        PERMANENT_SESSION_LIFETIME=datetime.timedelta(minutes=30),
    )
    with app.test_client() as test_client:
        yield test_client


@pytest.fixture
def conn():
    connection = db.connect(config.DATABASE_URL)
    try:
        yield connection
    finally:
        connection.close()


@pytest.fixture
def admin(client):
    client.post("/admin/login", data={"password": PASSWORD})
    return client


def book(conn, **overrides):
    values = {
        "field_id": FIELD_ID,
        "booking_date": DAY,
        "slot_start_hour": SLOT_HOUR,
        "guest_name": "Ana Ruiz",
        "guest_phone": "555 010 2201",
        "guest_email": "ana@example.com",
        "guest_notes": None,
        "price": 100,
        "confirmation_code": "482913",
        "access_token": "a" * 32,
    }
    values.update(overrides)
    return tables.insert_booking(conn, **values)


def block_form(**overrides):
    form = {
        "field_id": str(FIELD_ID),
        "block_date": DAY.isoformat(),
        "slot_start_hour": str(SLOT_HOUR),
        "note": "Resurfacing",
    }
    form.update(overrides)
    return form


def guest_form(**overrides):
    form = {
        "booking_date": DAY.isoformat(),
        "field_id": str(FIELD_ID),
        "slot_start_hour": str(SLOT_HOUR),
        "guest_name": "Bo Liang",
        "guest_phone": "555 010 2202",
        "guest_email": "bo@example.com",
        "guest_notes": "",
    }
    form.update(overrides)
    return form


def rows(conn):
    return list(db.fetch_all(conn, "SELECT * FROM blocks ORDER BY id"))


# --- create ---------------------------------------------------------------


def test_an_admin_blocks_a_slot_with_a_note(admin, conn):
    response = admin.post("/admin/blocks/new", data=block_form())

    assert response.status_code == 302
    assert f"date={DAY.isoformat()}" in response.headers["Location"]

    stored = rows(conn)
    assert len(stored) == 1
    assert stored[0]["field_id"] == FIELD_ID
    assert stored[0]["block_date"] == DAY
    assert stored[0]["slot_start_hour"] == SLOT_HOUR
    assert stored[0]["note"] == "Resurfacing"


def test_a_block_without_a_note_is_rejected(admin, conn):
    response = admin.post("/admin/blocks/new", data=block_form(note="   "))

    assert response.status_code == 422
    assert "reason for the Block" in response.get_data(as_text=True)
    assert rows(conn) == []


def test_a_duplicate_block_is_rejected_with_a_message(admin, conn):
    admin.post("/admin/blocks/new", data=block_form())

    response = admin.post("/admin/blocks/new", data=block_form())

    assert response.status_code == 422
    assert "already Blocked" in response.get_data(as_text=True)
    assert len(rows(conn)) == 1


def test_blocking_a_slot_with_a_confirmed_booking_is_refused(admin, conn):
    booking_id = book(conn)

    response = admin.post("/admin/blocks/new", data=block_form())

    body = response.get_data(as_text=True)
    assert response.status_code == 422
    assert "Cancel that Booking first" in body
    assert "482913" in body
    assert rows(conn) == []

    survivor = tables.booking_by_id(conn, booking_id)
    assert survivor["status"] == "confirmed"


def test_a_cancelled_booking_does_not_stop_a_block(admin, conn):
    booking_id = book(conn)
    admin.post(
        f"/admin/bookings/{booking_id}/cancel",
        data={"cancellation_reason": "Guest cancelled"},
    )

    response = admin.post("/admin/blocks/new", data=block_form())

    assert response.status_code == 302
    assert len(rows(conn)) == 1


# --- Guest-facing ---------------------------------------------------------


def test_a_blocked_slot_reads_as_blocked_not_taken_on_the_guest_grid(admin, conn):
    booking_id = book(conn, slot_start_hour=18)
    admin.post("/admin/blocks/new", data=block_form())

    body = admin.get(f"/?date={DAY.isoformat()}").get_data(as_text=True)

    assert _GUEST_UNAVAILABLE_BADGE in body
    assert _TAKEN_BADGE in body
    assert "Resurfacing" in body
    assert tables.booking_by_id(conn, booking_id)["status"] == "confirmed"


def test_the_admin_grid_shows_the_block_distinctly(admin, conn):
    admin.post("/admin/blocks/new", data=block_form())

    body = admin.get(f"/admin/grid?date={DAY.isoformat()}").get_data(as_text=True)

    assert _ADMIN_BLOCKED_BADGE in body
    assert "Resurfacing" in body


def test_a_guest_booking_a_blocked_slot_gets_unavailable_and_no_row(admin, conn):
    admin.post("/admin/blocks/new", data=block_form())

    response = admin.post("/book", data=guest_form())

    body = response.get_data(as_text=True)
    assert response.status_code == 422
    assert "unavailable" in body
    assert "just taken" not in body
    assert list(db.fetch_all(conn, "SELECT id FROM bookings")) == []


# --- edit -----------------------------------------------------------------


def test_an_admin_edits_a_blocks_date_slot_and_note(admin, conn):
    admin.post("/admin/blocks/new", data=block_form())
    block_id = rows(conn)[0]["id"]
    new_day = DAY + datetime.timedelta(days=1)

    response = admin.post(
        f"/admin/blocks/{block_id}/edit",
        data=block_form(
            block_date=new_day.isoformat(), slot_start_hour="10", note="Waterlogging"
        ),
    )

    assert response.status_code == 302
    stored = rows(conn)[0]
    assert stored["block_date"] == new_day
    assert stored["slot_start_hour"] == 10
    assert stored["note"] == "Waterlogging"

    new_grid = admin.get(f"/?date={new_day.isoformat()}").get_data(as_text=True)
    assert _GUEST_UNAVAILABLE_BADGE in new_grid
    assert "Waterlogging" in new_grid
    old_grid = admin.get(f"/?date={DAY.isoformat()}").get_data(as_text=True)
    assert _GUEST_UNAVAILABLE_BADGE not in old_grid


def test_editing_a_block_onto_a_booked_slot_is_refused(admin, conn):
    admin.post("/admin/blocks/new", data=block_form())
    block_id = rows(conn)[0]["id"]
    book(conn, slot_start_hour=10)
    before = rows(conn)[0]

    response = admin.post(
        f"/admin/blocks/{block_id}/edit", data=block_form(slot_start_hour="10")
    )

    assert response.status_code == 422
    assert "Cancel that Booking first" in response.get_data(as_text=True)
    after = rows(conn)[0]
    assert after["slot_start_hour"] == before["slot_start_hour"]
    assert after["note"] == before["note"]


def test_editing_a_block_onto_another_block_is_refused(admin, conn):
    admin.post("/admin/blocks/new", data=block_form())
    first_id = rows(conn)[0]["id"]
    admin.post("/admin/blocks/new", data=block_form(slot_start_hour="10"))

    response = admin.post(
        f"/admin/blocks/{first_id}/edit", data=block_form(slot_start_hour="10")
    )

    assert response.status_code == 422
    assert "already Blocked" in response.get_data(as_text=True)
    assert len(rows(conn)) == 2
    assert rows(conn)[0]["slot_start_hour"] == SLOT_HOUR


def test_editing_a_block_keeps_its_own_slot_accepted(admin, conn):
    """Saving a Block unchanged must not read it as a duplicate of itself."""
    admin.post("/admin/blocks/new", data=block_form(note="Resurfacing"))
    block_id = rows(conn)[0]["id"]

    response = admin.post(
        f"/admin/blocks/{block_id}/edit", data=block_form(note="Resurfacing, now dry")
    )

    assert response.status_code == 302
    assert len(rows(conn)) == 1
    assert rows(conn)[0]["note"] == "Resurfacing, now dry"


def test_a_block_cannot_be_moved_to_an_out_of_window_date(admin, conn):
    admin.post("/admin/blocks/new", data=block_form())
    block_id = rows(conn)[0]["id"]
    far_away = park.booking_window()[1] + datetime.timedelta(days=1)

    response = admin.post(
        f"/admin/blocks/{block_id}/edit",
        data=block_form(block_date=far_away.isoformat()),
    )

    assert response.status_code == 422
    assert "Choose a date from" in response.get_data(as_text=True)
    assert rows(conn)[0]["block_date"] == DAY


# --- delete ---------------------------------------------------------------


def test_an_admin_removes_a_block_and_the_slot_is_available_again(admin, conn):
    admin.post("/admin/blocks/new", data=block_form())
    block_id = rows(conn)[0]["id"]

    response = admin.post(f"/admin/blocks/{block_id}/delete")

    assert response.status_code == 302
    assert rows(conn) == []

    body = admin.get(f"/?date={DAY.isoformat()}").get_data(as_text=True)
    assert _GUEST_UNAVAILABLE_BADGE not in body
    assert "$100 — Book" in body


def test_removing_a_missing_block_is_a_404(admin):
    assert admin.post("/admin/blocks/999/delete").status_code == 404


# --- authentication -------------------------------------------------------


@pytest.mark.parametrize(
    "method,path",
    [
        ("get", "/admin/blocks/new"),
        ("post", "/admin/blocks/new"),
        ("get", "/admin/blocks/1/edit"),
        ("post", "/admin/blocks/1/edit"),
        ("get", "/admin/blocks/1/delete"),
        ("post", "/admin/blocks/1/delete"),
    ],
)
def test_an_unauthenticated_visitor_is_refused_every_block_route(client, method, path):
    response = getattr(client, method)(path)

    assert response.status_code == 302
    assert "/admin/login" in response.headers["Location"]
