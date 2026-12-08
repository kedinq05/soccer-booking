"""Admin Field management: list, create, edit, deactivate, delete.

The suite runs against the real test database, so every assertion is a page an
Admin or a Guest could see or a row that survived: a new Field on the grid, a
closed Field gone from it with its history intact, and a DELETE the foreign key
refuses.
"""

import datetime

import pymysql
import pytest
from werkzeug.security import generate_password_hash

from app import app, config, db, park, tables

PASSWORD = "shared-park-password"
DAY = park.default_date()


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


def book(conn, field_id=1, **overrides):
    values = {
        "field_id": field_id,
        "booking_date": DAY,
        "slot_start_hour": 16,
        "guest_name": "Ana Ruiz",
        "guest_phone": "555 010 2201",
        "guest_email": None,
        "guest_notes": None,
        "price": 100,
        "confirmation_code": "482913",
        "access_token": "a" * 32,
    }
    values.update(overrides)
    return tables.insert_booking(conn, **values)


def block(conn, field_id=1):
    db.execute(
        conn,
        "INSERT INTO blocks (field_id, block_date, slot_start_hour, note) "
        "VALUES (%s, %s, 10, 'Resurfacing')",
        (field_id, DAY),
    )


def field_form(**overrides):
    form = {"name": "Riverside Pitch", "surface": "grass", "active": "1"}
    form.update(overrides)
    return form


def field_names(conn):
    return [row["name"] for row in tables.all_fields(conn)]


def guest_grid(client):
    return client.get(f"/?date={DAY.isoformat()}").get_data(as_text=True)


def admin_grid(client):
    return client.get(f"/admin/grid?date={DAY.isoformat()}").get_data(as_text=True)


# --- list -----------------------------------------------------------------


def test_the_list_shows_every_field_with_name_surface_and_status(admin):
    body = admin.get("/admin/fields").get_data(as_text=True)

    assert "North Field" in body
    assert "West Field" in body
    assert "grass" in body and "turf" in body
    assert body.count("<span class=\"badge bg-success\">Active</span>") == 4
    assert "/admin/fields/1/edit" in body
    assert "/admin/fields/1/delete" in body


def test_the_list_shows_an_inactive_field_too(admin, conn):
    admin.post("/admin/fields/2/edit", data=field_form(
        name="South Field", surface="grass", active=""
    ))

    body = admin.get("/admin/fields").get_data(as_text=True)

    assert "South Field" in body
    assert "Inactive" in body


# --- create ---------------------------------------------------------------


def test_an_admin_adds_a_field_and_it_is_bookable(admin, conn):
    response = admin.post("/admin/fields/new", data=field_form())

    assert response.status_code == 302
    assert "created=Riverside+Pitch" in response.headers["Location"]
    assert "Riverside Pitch" in field_names(conn)
    assert "Riverside Pitch" in guest_grid(admin)


def test_an_inactive_new_field_stays_off_the_guest_grid(admin, conn):
    response = admin.post(
        "/admin/fields/new", data=field_form(name="Closed Pitch", active="")
    )

    assert response.status_code == 302
    stored = tables.field_by_name(conn, "Closed Pitch")
    assert stored["active"] == 0
    assert "Closed Pitch" not in guest_grid(admin)


def test_a_field_name_is_required(admin, conn):
    response = admin.post("/admin/fields/new", data=field_form(name="   "))

    assert response.status_code == 422
    assert "Please enter a Field name" in response.get_data(as_text=True)
    assert "Riverside Pitch" not in field_names(conn)


def test_a_field_name_has_a_length_limit(admin, conn):
    response = admin.post(
        "/admin/fields/new", data=field_form(name="x" * 81)
    )

    assert response.status_code == 422
    assert "80 characters or fewer" in response.get_data(as_text=True)
    assert len(field_names(conn)) == 4


def test_a_duplicate_field_name_is_rejected_with_a_message(admin, conn):
    response = admin.post("/admin/fields/new", data=field_form(name="North Field"))

    assert response.status_code == 422
    assert "already exists" in response.get_data(as_text=True)
    assert field_names(conn).count("North Field") == 1


def test_the_surface_is_required(admin, conn):
    response = admin.post("/admin/fields/new", data=field_form(surface=""))

    assert response.status_code == 422
    assert "Please enter the Field&#39;s surface" in response.get_data(as_text=True)


# --- edit -----------------------------------------------------------------


def test_an_admin_edits_a_fields_details_and_both_grids_follow(admin, conn):
    response = admin.post(
        "/admin/fields/1/edit",
        data=field_form(name="North Pitch", surface="turf"),
    )

    assert response.status_code == 302
    stored = tables.field_by_id(conn, 1)
    assert stored["name"] == "North Pitch"
    assert stored["surface"] == "turf"

    assert "North Pitch" in guest_grid(admin)
    assert "North Pitch" in admin_grid(admin)


def test_deactivating_a_field_hides_it_but_keeps_its_history(admin, conn):
    booking_id = book(conn, field_id=1)
    block(conn, field_id=1)

    response = admin.post(
        "/admin/fields/1/edit",
        data=field_form(name="North Field", surface="grass", active=""),
    )

    assert response.status_code == 302
    assert tables.field_by_id(conn, 1)["active"] == 0

    body = guest_grid(admin)
    assert "North Field" not in body
    assert "South Field" in body

    assert tables.booking_by_id(conn, booking_id)["status"] == "confirmed"
    assert db.fetch_one(conn, "SELECT id FROM blocks WHERE field_id = 1") is not None


def test_reactivating_a_field_puts_it_back_on_the_guest_grid(admin, conn):
    admin.post("/admin/fields/1/edit", data=field_form(
        name="North Field", surface="grass", active=""
    ))
    admin.post("/admin/fields/1/edit", data=field_form(
        name="North Field", surface="grass", active="1"
    ))

    assert "North Field" in guest_grid(admin)


def test_editing_onto_another_fields_name_is_rejected(admin, conn):
    response = admin.post(
        "/admin/fields/2/edit", data=field_form(name="North Field", surface="grass")
    )

    assert response.status_code == 422
    assert "already exists" in response.get_data(as_text=True)
    assert tables.field_by_id(conn, 2)["name"] == "South Field"


def test_editing_a_missing_field_is_a_404(admin):
    assert admin.get("/admin/fields/999/edit").status_code == 404


# --- delete ---------------------------------------------------------------


def test_deleting_an_unused_field_removes_it_from_both_grids(admin, conn):
    admin.post("/admin/fields/new", data=field_form(name="Spare Pitch"))
    spare = tables.field_by_name(conn, "Spare Pitch")

    response = admin.post(f"/admin/fields/{spare['id']}/delete")

    assert response.status_code == 302
    assert "deleted=Spare+Pitch" in response.headers["Location"]
    assert tables.field_by_id(conn, spare["id"]) is None

    body = guest_grid(admin)
    assert "Spare Pitch" not in body
    assert "Spare Pitch" not in admin_grid(admin)


def test_deleting_a_field_with_a_booking_is_rejected_and_changes_nothing(admin, conn):
    booking_id = book(conn, field_id=1)

    response = admin.post("/admin/fields/1/delete")

    body = response.get_data(as_text=True)
    assert response.status_code == 409
    assert "still has 1 Booking(s)" in body
    assert "cannot be deleted" in body
    assert tables.field_by_id(conn, 1) is not None
    assert tables.booking_by_id(conn, booking_id)["status"] == "confirmed"


def test_deleting_a_field_with_a_block_is_rejected_and_changes_nothing(admin, conn):
    block(conn, field_id=1)

    response = admin.post("/admin/fields/1/delete")

    body = response.get_data(as_text=True)
    assert response.status_code == 409
    assert "1 Block(s)" in body
    assert tables.field_by_id(conn, 1) is not None
    assert db.fetch_one(conn, "SELECT id FROM blocks WHERE field_id = 1") is not None


def test_the_foreign_key_itself_refuses_the_delete(conn):
    """The database, not the app, is what prevents an orphan."""
    book(conn, field_id=1)

    with pytest.raises(pymysql.err.IntegrityError) as raised:
        db.execute(conn, "DELETE FROM fields WHERE id = 1")

    assert raised.value.args[0] == 1451
    assert tables.field_by_id(conn, 1) is not None


def test_the_foreign_key_refuses_the_delete_for_a_block_alone(conn):
    block(conn, field_id=2)

    with pytest.raises(pymysql.err.IntegrityError):
        db.execute(conn, "DELETE FROM fields WHERE id = 2")

    assert tables.field_by_id(conn, 2) is not None


def test_deleting_a_missing_field_is_a_404(admin):
    assert admin.post("/admin/fields/999/delete").status_code == 404


# --- authentication -------------------------------------------------------


@pytest.mark.parametrize(
    "method,path",
    [
        ("get", "/admin/fields"),
        ("get", "/admin/fields/new"),
        ("post", "/admin/fields/new"),
        ("get", "/admin/fields/1/edit"),
        ("post", "/admin/fields/1/edit"),
        ("get", "/admin/fields/1/delete"),
        ("post", "/admin/fields/1/delete"),
    ],
)
def test_an_unauthenticated_visitor_is_refused_every_field_route(client, method, path):
    response = getattr(client, method)(path)

    assert response.status_code == 302
    assert "/admin/login" in response.headers["Location"]
