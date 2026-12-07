"""Admin Cancellation and the freed Slot, through HTTP and against the database.

The suite runs against the real test database, so every assertion here is a row
an Admin or a Guest could see: the Booking that survived, the Slot that went
back on sale, and the constraint that still refuses a double Booking.
"""

import datetime

import pymysql
import pytest
from werkzeug.security import generate_password_hash

from app import app, bands, config, db, park, tables

PASSWORD = "shared-park-password"
DAY = park.default_date()
SLOT_HOUR = 16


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
    """Insert one confirmed Booking directly, so a test can choose its Slot."""
    values = {
        "field_id": 1,
        "booking_date": DAY,
        "slot_start_hour": SLOT_HOUR,
        "guest_name": "Ana Ruiz",
        "guest_phone": "555 010 2201",
        "guest_email": "ana@example.com",
        "guest_notes": "Team name: Falcons",
        "price": 100,
        "confirmation_code": "482913",
        "access_token": "a" * 32,
    }
    values.update(overrides)
    return tables.insert_booking(conn, **values)


def guest_form(**overrides):
    form = {
        "booking_date": DAY.isoformat(),
        "field_id": "1",
        "slot_start_hour": str(SLOT_HOUR),
        "guest_name": "Bo Liang",
        "guest_phone": "555 010 2202",
        "guest_email": "bo@example.com",
        "guest_notes": "",
    }
    form.update(overrides)
    return form


def grid_page_for_day(client):
    return client.get(f"/?date={DAY.isoformat()}").get_data(as_text=True)


def admin_grid_for_day(client):
    return client.get(f"/admin/grid?date={DAY.isoformat()}").get_data(as_text=True)


# The legend mentions both words, so count the badges themselves.
_TAKEN_BADGE = 'badge bg-secondary">Taken<'
_BOOKED_BADGE = 'badge bg-secondary">Booked<'


# --- cancelling -----------------------------------------------------------


def test_an_admin_cancels_a_booking_with_a_reason(admin, conn):
    booking_id = book(conn)

    response = admin.post(
        f"/admin/bookings/{booking_id}/cancel",
        data={"cancellation_reason": "Guest rang to cancel, rain"},
    )

    assert response.status_code == 302
    assert "cancelled=482913" in response.headers["Location"]

    stored = tables.booking_by_id(conn, booking_id)
    assert stored["status"] == "cancelled"
    assert stored["cancellation_reason"] == "Guest rang to cancel, rain"
    assert stored["cancelled_at"] is not None


def test_the_cancelled_row_keeps_its_guest_price_and_code(admin, conn):
    booking_id = book(conn)
    before = tables.booking_by_id(conn, booking_id)

    admin.post(
        f"/admin/bookings/{booking_id}/cancel",
        data={"cancellation_reason": "Called in sick"},
    )

    after = tables.booking_by_id(conn, booking_id)
    assert after["id"] == before["id"]
    assert after["guest_name"] == "Ana Ruiz"
    assert after["guest_phone"] == "555 010 2201"
    assert after["guest_email"] == "ana@example.com"
    assert after["guest_notes"] == "Team name: Falcons"
    assert after["price"] == before["price"]
    assert after["confirmation_code"] == "482913"
    assert after["access_token"] == before["access_token"]
    assert after["field_id"] == before["field_id"]
    assert after["booking_date"] == before["booking_date"]
    assert after["slot_start_hour"] == before["slot_start_hour"]


def test_the_cancel_form_shows_the_booking_it_will_release(admin, conn):
    booking_id = book(conn)

    body = admin.get(f"/admin/bookings/{booking_id}/cancel").get_data(as_text=True)

    assert "Ana Ruiz" in body
    assert "North Field" in body
    assert "16:00–18:00" in body
    assert "482913" in body
    assert 'name="cancellation_reason"' in body


def test_cancelling_from_the_booking_list_returns_there_with_a_confirmation(
    admin, conn
):
    booking_id = book(conn)
    back = f"/admin/bookings?date={DAY.isoformat()}"

    response = admin.post(
        f"/admin/bookings/{booking_id}/cancel",
        data={"cancellation_reason": "Guest rang", "next": back},
    )

    assert response.status_code == 302
    assert response.headers["Location"].startswith(back)

    body = admin.get(response.headers["Location"]).get_data(as_text=True)
    assert "482913 was cancelled and its Slot is free again" in body
    assert "Guest rang" in body


def test_cancelling_from_the_grid_returns_to_the_same_grid(admin, conn):
    booking_id = book(conn)

    response = admin.post(
        f"/admin/bookings/{booking_id}/cancel",
        data={
            "cancellation_reason": "Guest rang",
            "next": f"/admin/grid?date={DAY.isoformat()}",
        },
    )

    assert response.status_code == 302
    body = admin.get(response.headers["Location"]).get_data(as_text=True)
    assert "482913 was cancelled and its Slot is free again" in body


# --- the reason is required -----------------------------------------------


@pytest.mark.parametrize("reason", ["", "   ", "\n\t "])
def test_a_cancellation_without_a_reason_is_refused_and_nothing_changes(
    admin, conn, reason
):
    booking_id = book(conn)

    response = admin.post(
        f"/admin/bookings/{booking_id}/cancel",
        data={"cancellation_reason": reason},
    )

    assert response.status_code == 422
    assert "reason for the Cancellation" in response.get_data(as_text=True)

    stored = tables.booking_by_id(conn, booking_id)
    assert stored["status"] == "confirmed"
    assert stored["cancellation_reason"] is None
    assert stored["cancelled_at"] is None


def test_a_missing_reason_field_is_refused(admin, conn):
    booking_id = book(conn)

    response = admin.post(f"/admin/bookings/{booking_id}/cancel", data={})

    assert response.status_code == 422
    assert tables.booking_by_id(conn, booking_id)["status"] == "confirmed"


def test_an_over_long_reason_is_refused(admin, conn):
    booking_id = book(conn)

    response = admin.post(
        f"/admin/bookings/{booking_id}/cancel",
        data={"cancellation_reason": "x" * 256},
    )

    assert response.status_code == 422
    assert "255 characters or fewer" in response.get_data(as_text=True)
    assert tables.booking_by_id(conn, booking_id)["status"] == "confirmed"


# --- cancelling twice -----------------------------------------------------


def test_cancelling_an_already_cancelled_booking_keeps_one_reason(admin, conn):
    booking_id = book(conn)
    admin.post(
        f"/admin/bookings/{booking_id}/cancel",
        data={"cancellation_reason": "First reason"},
    )

    response = admin.post(
        f"/admin/bookings/{booking_id}/cancel",
        data={"cancellation_reason": "Second reason"},
    )

    assert response.status_code in (409, 200)
    body = response.get_data(as_text=True)
    assert "already cancelled" in body.lower()

    stored = tables.booking_by_id(conn, booking_id)
    assert stored["status"] == "cancelled"
    assert stored["cancellation_reason"] == "First reason"


def test_the_second_cancellation_never_overwrites_the_reason(admin, conn):
    booking_id = book(conn)
    admin.post(
        f"/admin/bookings/{booking_id}/cancel",
        data={"cancellation_reason": "Kept"},
    )
    admin.get(f"/admin/bookings/{booking_id}/cancel")
    admin.post(
        f"/admin/bookings/{booking_id}/cancel",
        data={"cancellation_reason": "Discarded"},
    )

    assert tables.booking_by_id(conn, booking_id)["cancellation_reason"] == "Kept"


# --- the Slot comes back --------------------------------------------------


def test_the_guest_grid_shows_the_freed_slot_available_with_its_price(admin, conn):
    booking_id = book(conn)
    price = tables.rates_by_band(conn)[bands.band_for(DAY, SLOT_HOUR)]

    assert _TAKEN_BADGE in grid_page_for_day(admin)

    admin.post(
        f"/admin/bookings/{booking_id}/cancel",
        data={"cancellation_reason": "Guest rang"},
    )

    body = grid_page_for_day(admin)
    assert _TAKEN_BADGE not in body
    assert (
        f"/book?date={DAY.isoformat()}&amp;field=1&amp;slot={SLOT_HOUR}" in body
    )
    assert f"${price}" in body


def test_the_admin_grid_shows_the_freed_slot_available_with_its_price(admin, conn):
    booking_id = book(conn)
    price = tables.rates_by_band(conn)[bands.band_for(DAY, SLOT_HOUR)]

    assert _BOOKED_BADGE in admin_grid_for_day(admin)

    admin.post(
        f"/admin/bookings/{booking_id}/cancel",
        data={"cancellation_reason": "Guest rang"},
    )

    body = admin_grid_for_day(admin)
    assert _BOOKED_BADGE not in body
    assert f"${price} — available" in body


def test_the_admin_grid_lists_who_holds_a_slot_before_it_is_cancelled(admin, conn):
    book(conn)
    body = admin_grid_for_day(admin)

    assert "Ana Ruiz" in body
    assert "555 010 2201" in body
    assert "482913" in body


# --- the freed Slot is really bookable ------------------------------------


def test_a_guest_books_the_freed_slot_and_the_grid_shows_it_taken(admin, conn):
    booking_id = book(conn)
    admin.post(
        f"/admin/bookings/{booking_id}/cancel",
        data={"cancellation_reason": "Guest rang"},
    )

    response = admin.post("/book", data=guest_form())

    assert response.status_code == 302
    assert response.headers["Location"].startswith("/bookings/")

    confirmed = db.fetch_all(
        conn,
        "SELECT * FROM bookings WHERE status = 'confirmed'",
    )
    assert len(confirmed) == 1
    assert confirmed[0]["guest_name"] == "Bo Liang"
    assert confirmed[0]["slot_start_hour"] == SLOT_HOUR

    assert _TAKEN_BADGE in grid_page_for_day(admin)


def test_the_freed_slot_keeps_the_price_of_its_band_for_the_new_guest(admin, conn):
    booking_id = book(conn, price=1)
    admin.post(
        f"/admin/bookings/{booking_id}/cancel",
        data={"cancellation_reason": "Guest rang"},
    )

    admin.post("/book", data=guest_form())

    new_booking = db.fetch_one(
        conn, "SELECT price FROM bookings WHERE status = 'confirmed'"
    )
    assert new_booking["price"] == tables.rates_by_band(conn)[
        bands.band_for(DAY, SLOT_HOUR)
    ]


# --- the database is the guard --------------------------------------------


def test_the_database_refuses_a_second_confirmed_booking_after_a_cancellation(
    admin, conn
):
    booking_id = book(conn)
    admin.post(
        f"/admin/bookings/{booking_id}/cancel",
        data={"cancellation_reason": "Guest rang"},
    )

    tables.insert_booking(
        conn,
        field_id=1,
        booking_date=DAY,
        slot_start_hour=SLOT_HOUR,
        guest_name="Bo Liang",
        guest_phone="555 010 2202",
        guest_email=None,
        guest_notes=None,
        price=100,
        confirmation_code="571024",
        access_token="b" * 32,
    )

    with pytest.raises(pymysql.err.IntegrityError):
        tables.insert_booking(
            conn,
            field_id=1,
            booking_date=DAY,
            slot_start_hour=SLOT_HOUR,
            guest_name="Cara Doyle",
            guest_phone="555 010 2203",
            guest_email=None,
            guest_notes=None,
            price=100,
            confirmation_code="639175",
            access_token="c" * 32,
        )


def test_the_app_reports_a_lost_race_as_just_taken(admin, conn):
    """A confirmed Booking that appears after validation still loses at the DB."""
    book(conn)

    response = admin.post("/book", data=guest_form())

    assert response.status_code in (409, 422)
    assert "just taken, please pick another" in response.get_data(as_text=True)
    assert len(db.fetch_all(conn, "SELECT id FROM bookings")) == 1


def test_any_number_of_cancelled_bookings_share_a_slot_after_cancelling(
    admin, conn
):
    first = book(conn)
    admin.post(
        f"/admin/bookings/{first}/cancel",
        data={"cancellation_reason": "Guest rang"},
    )
    second = tables.insert_booking(
        conn,
        field_id=1,
        booking_date=DAY,
        slot_start_hour=SLOT_HOUR,
        guest_name="Bo Liang",
        guest_phone="555 010 2202",
        guest_email=None,
        guest_notes=None,
        price=100,
        confirmation_code="571024",
        access_token="b" * 32,
    )
    admin.post(
        f"/admin/bookings/{second}/cancel",
        data={"cancellation_reason": "Also rang"},
    )

    cancelled = db.fetch_all(
        conn,
        "SELECT id FROM bookings WHERE status = 'cancelled' "
        "AND field_id = 1 AND booking_date = %s AND slot_start_hour = %s",
        (DAY, SLOT_HOUR),
    )
    assert len(cancelled) == 2


def test_the_cancelled_booking_still_prints_from_its_confirmation_link(admin, conn):
    booking_id = book(conn)
    admin.post(
        f"/admin/bookings/{booking_id}/cancel",
        data={"cancellation_reason": "Guest rang"},
    )

    response = admin.get("/bookings/" + "a" * 32)
    assert response.status_code == 200
    assert "482913" in response.get_data(as_text=True)


# --- access ---------------------------------------------------------------


@pytest.mark.parametrize(
    "method", ["get", "post"],
)
def test_a_visitor_who_is_not_signed_in_cannot_cancel(client, conn, method):
    booking_id = book(conn)

    response = getattr(client, method)(
        f"/admin/bookings/{booking_id}/cancel",
        data={"cancellation_reason": "Anonymous"},
    )

    assert response.status_code == 302
    assert response.headers["Location"].startswith("/admin/login")

    stored = tables.booking_by_id(conn, booking_id)
    assert stored["status"] == "confirmed"
    assert stored["cancellation_reason"] is None


def test_a_guest_session_cannot_cancel(client, conn):
    booking_id = book(conn)
    client.set_cookie("session", "guest-session-value")

    response = client.post(
        f"/admin/bookings/{booking_id}/cancel",
        data={"cancellation_reason": "Guest trying it"},
    )

    assert response.status_code == 302
    assert tables.booking_by_id(conn, booking_id)["status"] == "confirmed"


def test_the_admin_grid_is_refused_to_a_visitor_who_is_not_signed_in(client):
    response = client.get("/admin/grid")

    assert response.status_code == 302
    assert response.headers["Location"].startswith("/admin/login")


def test_a_cancellation_cannot_be_redirected_off_site(admin, conn):
    booking_id = book(conn)

    response = admin.post(
        f"/admin/bookings/{booking_id}/cancel",
        data={
            "cancellation_reason": "Guest rang",
            "next": "https://example.com/steal",
        },
    )

    assert response.status_code == 302
    assert not response.headers["Location"].startswith("http")
    assert response.headers["Location"].startswith("/admin")


def test_cancelling_an_unknown_booking_returns_404(admin):
    assert admin.get("/admin/bookings/999999/cancel").status_code == 404
