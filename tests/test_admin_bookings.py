"""The Admin Booking lookup and contact edit, through Flask's test client.

The suite runs against the real test database, so every assertion here is a row
an Admin could see or a row that survived an edit.
"""

import datetime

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


def book(conn, **overrides):
    """Insert one Booking directly, so a test can choose its Slot and status."""
    values = {
        "field_id": 1,
        "booking_date": DAY,
        "slot_start_hour": 16,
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


def cancel(conn, booking_id, reason):
    db.execute(
        conn,
        "UPDATE bookings SET status = 'cancelled', cancellation_reason = %s, "
        "cancelled_at = NOW() WHERE id = %s",
        (reason, booking_id),
    )


# --- access ---------------------------------------------------------------


@pytest.mark.parametrize(
    "method, path",
    [
        ("get", "/admin"),
        ("get", "/admin/bookings"),
        ("get", "/admin/bookings?q=482913"),
        ("get", "/admin/bookings/1/contact"),
        ("post", "/admin/bookings/1/contact"),
    ],
)
def test_a_visitor_who_is_not_signed_in_is_sent_to_login(client, conn, method, path):
    booking_id = book(conn)
    body = {"guest_name": "Someone Else", "guest_phone": "555 010 1111"}

    response = getattr(client, method)(
        path.replace("/1/", f"/{booking_id}/"), data=body
    )

    assert response.status_code == 302
    assert response.headers["Location"].startswith("/admin/login")


def test_a_guest_cannot_reach_the_lookup_tool(client, conn):
    book(conn)
    client.set_cookie("session", "guest-session-value")

    response = client.get("/admin/bookings")
    assert response.status_code == 302
    assert "Ana Ruiz" not in client.get("/admin/bookings?q=5550102201").get_data(
        as_text=True
    )


# --- the date list --------------------------------------------------------


def test_the_list_of_a_date_shows_field_guest_phone_price_and_code(admin, conn):
    book(conn)
    book(
        conn,
        field_id=3,
        slot_start_hour=10,
        guest_name="Bo Liang",
        guest_phone="555 010 2202",
        guest_email=None,
        price=80,
        confirmation_code="571024",
        access_token="b" * 32,
    )

    body = admin.get(f"/admin/bookings?date={DAY.isoformat()}").get_data(as_text=True)

    assert "North Field" in body
    assert "East Field" in body
    assert "Ana Ruiz" in body
    assert "Bo Liang" in body
    assert "555 010 2201" in body
    assert "555 010 2202" in body
    assert "$100" in body
    assert "$80" in body
    assert "482913" in body
    assert "571024" in body


def test_bookings_for_other_dates_are_not_listed(admin, conn):
    book(conn, booking_date=DAY + datetime.timedelta(days=2),
         confirmation_code="111111", access_token="c" * 32)

    body = admin.get(f"/admin/bookings?date={DAY.isoformat()}").get_data(as_text=True)
    assert "111111" not in body


def test_an_admin_can_pick_any_date_in_the_window(admin, conn):
    later = DAY + datetime.timedelta(days=5)
    book(conn, booking_date=later, confirmation_code="222222", access_token="d" * 32)

    body = admin.get(f"/admin/bookings?date={later.isoformat()}").get_data(as_text=True)
    assert "222222" in body
    assert later.strftime("%A %d %B %Y") in body


def test_a_date_outside_the_window_is_refused_with_a_message(admin, conn):
    response = admin.get("/admin/bookings?date=1999-01-01")
    assert response.status_code == 200
    assert "not a date the park takes bookings for" in response.get_data(as_text=True)


def test_the_list_defaults_to_tomorrow_when_no_date_is_given(admin, conn):
    book(conn)
    body = admin.get("/admin/bookings").get_data(as_text=True)
    assert park.default_date().strftime("%A %d %B %Y") in body
    assert "482913" in body


# --- cancelled Bookings ---------------------------------------------------


def test_a_cancelled_booking_is_listed_marked_and_with_its_reason(admin, conn):
    booking_id = book(conn)
    cancel(conn, booking_id, "Guest rang to cancel, rain")

    body = admin.get(f"/admin/bookings?date={DAY.isoformat()}").get_data(as_text=True)

    assert "Ana Ruiz" in body
    assert "Cancelled" in body
    assert "Guest rang to cancel, rain" in body


# --- the confirmation page a Guest keeps ----------------------------------


def test_a_confirmed_confirmation_page_is_unchanged(admin, conn):
    """D4: a live Booking still reads as confirmed, success banner and all."""
    book(conn)

    body = admin.get("/bookings/" + "a" * 32).get_data(as_text=True)

    assert "<title>Booking confirmed — Riverside Park" in body
    assert '<span class="section-heading-lower">Booking confirmed</span>' in body
    assert "Your Confirmation code is" in body
    assert 'class="alert alert-success"' in body
    assert "cancelled" not in body.lower()
    assert "alert-danger" not in body
    assert "cancellation-notice" not in body


def test_a_cancelled_confirmation_page_says_so_in_the_heading_and_a_warning(
    admin, conn
):
    """D4: the printed page must not claim a released Booking is confirmed."""
    booking_id = book(conn)
    admin.post(
        f"/admin/bookings/{booking_id}/cancel",
        data={"cancellation_reason": "Guest rang to cancel, rain"},
    )

    body = admin.get("/bookings/" + "a" * 32).get_data(as_text=True)

    assert "<title>Booking cancelled — Riverside Park" in body
    assert '<span class="section-heading-lower">Booking cancelled</span>' in body
    assert "Booking confirmed" not in body

    assert 'class="alert alert-danger cancellation-notice"' in body
    assert "This Booking was cancelled." in body
    assert "The Slot is no longer" in body
    assert "Reason:" in body
    assert "Guest rang to cancel, rain" in body

    assert "Your Confirmation code is" not in body
    assert "alert-success" not in body


def test_the_cancelled_page_still_prints_the_booking_details(admin, conn):
    booking_id = book(conn)
    admin.post(
        f"/admin/bookings/{booking_id}/cancel",
        data={"cancellation_reason": "Guest rang"},
    )

    body = admin.get("/bookings/" + "a" * 32).get_data(as_text=True)

    assert "482913" in body
    assert "Ana Ruiz" in body
    assert "North Field" in body
    assert "16:00–18:00" in body
    assert "$100" in body
    assert "Print this page" in body


# --- search ---------------------------------------------------------------


def test_searching_by_confirmation_code_returns_the_booking(admin, conn):
    book(conn)
    book(conn, booking_date=DAY + datetime.timedelta(days=3), field_id=2,
         slot_start_hour=12, guest_name="Cara Doyle",
         guest_phone="555 010 2203", confirmation_code="639175",
         access_token="e" * 32)

    body = admin.get("/admin/bookings?q=639175").get_data(as_text=True)

    assert "Cara Doyle" in body
    assert "Ana Ruiz" not in body


def test_the_code_search_is_exact_so_a_prefix_is_not_a_code_match(admin, conn):
    book(conn)

    body = admin.get("/admin/bookings?q=48291").get_data(as_text=True)
    assert "Ana Ruiz" not in body
    assert "No Bookings match that search" in body


@pytest.mark.parametrize(
    "typed",
    [
        "5550102201",
        "555 010 2201",
        "555-010-2201",
        "(555) 010-2201",
        "+555 010 2201",
        "+1 (555) 010-2201",
    ],
)
def test_phone_search_ignores_spaces_dashes_brackets_and_a_leading_plus(
    admin, conn, typed
):
    book(conn)

    body = admin.get("/admin/bookings", query_string={"q": typed}).get_data(
        as_text=True
    )
    assert "Ana Ruiz" in body
    assert "482913" in body


def test_phone_search_matches_a_stored_number_written_with_punctuation(admin, conn):
    book(conn, guest_phone="(555) 010-2201")

    body = admin.get("/admin/bookings?q=5550102201").get_data(as_text=True)
    assert "Ana Ruiz" in body


def test_a_search_with_no_matches_says_so_plainly(admin, conn):
    book(conn)

    body = admin.get("/admin/bookings?q=999999").get_data(as_text=True)
    assert "No Bookings match that search" in body
    assert "Ana Ruiz" not in body


def test_a_search_too_short_to_identify_a_booking_is_refused(admin, conn):
    book(conn)
    body = admin.get("/admin/bookings?q=5").get_data(as_text=True)
    assert "six-digit Confirmation code" in body


# --- the join -------------------------------------------------------------


class _RecordingConnection:
    """Pass-through connection that remembers every statement executed."""

    def __init__(self, connection):
        self._connection = connection
        self.statements = []

    def cursor(self, *args, **kwargs):
        cursor = self._connection.cursor(*args, **kwargs)
        statements = self.statements

        class RecordingCursor:
            def __enter__(self):
                cursor.__enter__()
                return self

            def __exit__(self, *exc_info):
                return cursor.__exit__(*exc_info)

            def execute(self, sql, params=None):
                statements.append(" ".join(sql.split()))
                return cursor.execute(sql, params or ())

            def fetchall(self):
                return cursor.fetchall()

            def fetchone(self):
                return cursor.fetchone()

        return RecordingCursor()


def test_the_list_fetches_field_names_with_one_joined_query(conn):
    book(conn)
    recording = _RecordingConnection(conn)

    rows = tables.bookings_on(recording, DAY)

    selects = [sql for sql in recording.statements if sql.upper().startswith("SELECT")]
    assert len(selects) == 1, "the list must not do a per-row Field lookup"
    assert "INNER JOIN FIELDS" in selects[0].upper()
    assert rows
    assert all(row["field_name"] for row in rows)


def test_a_booking_is_never_shown_without_its_field_name(admin, conn):
    book(conn)
    db.execute(conn, "UPDATE fields SET name = 'North Pitch' WHERE id = 1")

    body = admin.get(f"/admin/bookings?date={DAY.isoformat()}").get_data(as_text=True)

    assert "North Pitch" in body
    assert "North Field" not in body
    assert "None" not in body


# --- editing contact details ----------------------------------------------


def test_an_admin_corrects_a_phone_number_and_it_persists(admin, conn):
    booking_id = book(conn, guest_phone="555 010 220")

    response = admin.post(
        f"/admin/bookings/{booking_id}/contact",
        data={
            "guest_name": "Ana Ruiz",
            "guest_phone": "555 010 2201",
            "guest_email": "ana.ruiz@example.com",
        },
    )
    assert response.status_code == 302
    assert "date={}".format(DAY.isoformat()) in response.headers["Location"]
    assert "saved=482913" in response.headers["Location"]

    stored = tables.booking_by_id(conn, booking_id)
    assert stored["guest_phone"] == "555 010 2201"
    assert stored["guest_email"] == "ana.ruiz@example.com"

    body = admin.get(
        f"/admin/bookings?date={DAY.isoformat()}&saved=482913"
    ).get_data(as_text=True)
    assert "555 010 2201" in body
    assert "were saved" in body


def test_editing_contact_details_cannot_move_the_booking(admin, conn):
    booking_id = book(conn)

    admin.post(
        f"/admin/bookings/{booking_id}/contact",
        data={
            "guest_name": "Ana Ruiz",
            "guest_phone": "555 010 2201",
            "guest_email": "ana@example.com",
            "field_id": "4",
            "booking_date": (DAY + datetime.timedelta(days=9)).isoformat(),
            "slot_start_hour": "8",
        },
    )

    stored = tables.booking_by_id(conn, booking_id)
    assert stored["field_id"] == 1
    assert stored["booking_date"] == DAY
    assert stored["slot_start_hour"] == 16


@pytest.mark.parametrize(
    "overrides, message",
    [
        ({"guest_name": ""}, "Please enter"),
        ({"guest_name": "x" * 121}, "120 characters or fewer"),
        ({"guest_phone": ""}, "phone number"),
        ({"guest_phone": "abc"}, "Phone numbers may contain"),
        ({"guest_phone": "12345"}, "7 to 15 digits"),
        ({"guest_email": "not-an-email"}, "email address like"),
    ],
)
def test_an_invalid_edit_is_rejected_and_nothing_is_saved(
    admin, conn, overrides, message
):
    booking_id = book(conn)
    form = {
        "guest_name": "Corrected Name",
        "guest_phone": "555 010 9999",
        "guest_email": "new@example.com",
    }
    form.update(overrides)

    response = admin.post(f"/admin/bookings/{booking_id}/contact", data=form)

    assert response.status_code == 422
    body = response.get_data(as_text=True)
    assert message in body
    assert "Nothing was saved" in body

    stored = tables.booking_by_id(conn, booking_id)
    assert stored["guest_name"] == "Ana Ruiz"
    assert stored["guest_phone"] == "555 010 2201"
    assert stored["guest_email"] == "ana@example.com"


def test_an_empty_email_is_accepted(admin, conn):
    booking_id = book(conn)

    response = admin.post(
        f"/admin/bookings/{booking_id}/contact",
        data={"guest_name": "Ana Ruiz", "guest_phone": "555 010 2201",
              "guest_email": ""},
    )
    assert response.status_code == 302
    assert tables.booking_by_id(conn, booking_id)["guest_email"] is None


def test_the_edit_form_shows_the_booking_it_will_change(admin, conn):
    booking_id = book(conn)

    body = admin.get(f"/admin/bookings/{booking_id}/contact").get_data(as_text=True)

    assert "Ana Ruiz" in body
    assert "555 010 2201" in body
    assert "North Field" in body
    assert "482913" in body
    assert 'value="Ana Ruiz"' in body


# --- escaping -------------------------------------------------------------


def test_guest_text_with_html_is_rendered_escaped_in_the_list(admin, conn):
    book(
        conn,
        guest_name='<script>alert("name")</script>',
        guest_phone="<b>555</b> 010 2201",
        guest_email="<img src=x onerror=alert(1)>@example.com",
    )

    body = admin.get(f"/admin/bookings?date={DAY.isoformat()}").get_data(as_text=True)

    assert '<script>alert("name")</script>' not in body
    assert "&lt;script&gt;" in body
    assert "<img src=x" not in body
    assert "<b>555</b>" not in body


def test_guest_text_with_html_is_rendered_escaped_in_the_edit_form(admin, conn):
    booking_id = book(conn, guest_name="<script>alert(1)</script>")

    body = admin.get(f"/admin/bookings/{booking_id}/contact").get_data(as_text=True)

    assert "<script>alert(1)</script>" not in body
    assert "&lt;script&gt;" in body
