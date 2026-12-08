"""The booking path through the HTTP seam, against the real test database."""

import datetime
import html
import re

import pytest

from app import app, bands, db, park, tables

TOMORROW = park.default_date()


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("ADMIN_PASSWORD_HASH", "pbkdf2:sha256:600000$test$test")
    monkeypatch.setenv("SESSION_SECRET", "test-only-session-secret")
    app.config.update(TESTING=True)
    with app.test_client() as test_client:
        yield test_client


@pytest.fixture
def conn():
    from app import config

    connection = db.connect(config.DATABASE_URL)
    try:
        yield connection
    finally:
        connection.close()


def valid_form(**overrides):
    form = {
        "booking_date": TOMORROW.isoformat(),
        "field_id": "1",
        "slot_start_hour": "16",
        "guest_name": "Ana Ruiz",
        "guest_phone": "555 010 2201",
        "guest_email": "ana@example.com",
        "guest_notes": "Team name: Falcons",
    }
    form.update(overrides)
    return form


def confirmed_rows(connection):
    return db.fetch_all(
        connection,
        "SELECT * FROM bookings WHERE status = 'confirmed'",
    )


# --- the form -------------------------------------------------------------


def test_available_cell_leads_to_a_form_with_date_field_slot_and_price(client):
    page = client.get("/").get_data(as_text=True)
    link = re.search(r'href="(/book\?[^"]+)"', page)
    assert link, "an available cell should link to the booking form"

    form_page = client.get(html.unescape(link.group(1)))
    assert form_page.status_code == 200

    body = form_page.get_data(as_text=True)
    slot = int(re.search(r"slot=(\d+)", link.group(1)).group(1))
    field_id = int(re.search(r"field=(\d+)", link.group(1)).group(1))
    assert TOMORROW.strftime("%A %d %B %Y") in body
    assert "North Field" in body
    assert park.slot_label(slot) in body
    assert f"${bands_price(TOMORROW, slot)}" in body
    assert "paid at the Field" in body
    assert f'value="{field_id}"' in body


def test_the_form_shows_the_total_before_submission(client):
    response = client.get(
        f"/book?date={TOMORROW.isoformat()}&field=1&slot=16"
    )
    body = response.get_data(as_text=True)
    price = bands_price(TOMORROW, 16)
    assert "Total" in body
    assert f"${price}" in body
    assert f"Book this Slot for ${price}" in body


def test_the_form_carries_name_phone_email_and_notes_inputs(client):
    body = client.get(f"/book?date={TOMORROW.isoformat()}&field=1&slot=16").get_data(
        as_text=True
    )
    for name in ("guest_name", "guest_phone", "guest_email", "guest_notes"):
        assert f'name="{name}"' in body
    assert 'type="tel"' in body
    assert 'type="email"' in body


@pytest.mark.parametrize(
    "query",
    [
        "date=1999-01-01&field=1&slot=16",
        "date={tomorrow}&field=99&slot=16",
        "date={tomorrow}&field=1&slot=9",
        "date={tomorrow}&field=1",
        "field=1&slot=16",
    ],
)
def test_a_form_for_an_unofferable_slot_redirects_to_the_grid(client, query):
    url = "/book?" + query.format(tomorrow=TOMORROW.isoformat())
    response = client.get(url)
    assert response.status_code == 302
    assert response.headers["Location"].startswith("/")


# --- the happy path -------------------------------------------------------


def test_submitting_creates_a_confirmed_booking_and_redirects(client, conn):
    response = client.post("/book", data=valid_form())
    assert response.status_code == 302

    location = response.headers["Location"]
    assert location.startswith("/bookings/")

    rows = confirmed_rows(conn)
    assert len(rows) == 1
    record = rows[0]
    assert record["guest_name"] == "Ana Ruiz"
    assert record["guest_phone"] == "555 010 2201"
    assert record["guest_email"] == "ana@example.com"
    assert record["guest_notes"] == "Team name: Falcons"
    assert record["field_id"] == 1
    assert record["slot_start_hour"] == 16
    assert record["booking_date"] == TOMORROW
    assert record["price"] == bands_price(TOMORROW, 16)
    assert f"/bookings/{record['access_token']}" == location


def test_the_confirmation_code_is_six_digits(client, conn):
    client.post("/book", data=valid_form())
    record = confirmed_rows(conn)[0]
    assert re.fullmatch(r"[0-9]{6}", record["confirmation_code"])


def test_email_and_notes_are_optional(client, conn):
    response = client.post(
        "/book",
        data=valid_form(guest_email="", guest_notes=""),
    )
    assert response.status_code == 302
    record = confirmed_rows(conn)[0]
    assert record["guest_email"] is None
    assert record["guest_notes"] is None


def test_the_recorded_price_is_the_band_price_at_booking_time(client, conn):
    client.post("/book", data=valid_form(slot_start_hour="12"))
    record = confirmed_rows(conn)[0]
    assert record["price"] == bands_price(TOMORROW, 12)


def test_changing_a_rate_leaves_an_existing_booking_price_alone(client, conn):
    client.post("/book", data=valid_form())
    quoted = confirmed_rows(conn)[0]["price"]

    db.execute(conn, "UPDATE rates SET price = 999 WHERE band = 'high'")
    db.execute(conn, "UPDATE rates SET price = 999")

    record = db.fetch_one(conn, "SELECT price FROM bookings")
    assert record["price"] == quoted

    page = client.get(f"/bookings/{confirmed_rows(conn)[0]['access_token']}")
    assert f"${quoted}" in page.get_data(as_text=True)


# --- the confirmation page ------------------------------------------------


def test_the_confirmation_page_shows_everything_the_guest_needs(client, conn):
    client.post("/book", data=valid_form())
    record = confirmed_rows(conn)[0]
    body = client.get(f"/bookings/{record['access_token']}").get_data(as_text=True)

    assert TOMORROW.strftime("%A %d %B %Y") in body
    assert "North Field" in body
    assert "16:00–18:00" in body
    assert f"${record['price']}" in body
    assert "Ana Ruiz" in body
    assert record["confirmation_code"] in body
    assert "paid at the Field" in body
    assert "ring the park" in body
    assert "phone only" in body
    assert "No email is sent" in body
    assert "Bookmark or save this link" in body
    assert "Print" in body


def test_an_unknown_token_returns_404(client):
    assert client.get("/bookings/" + "f" * 32).status_code == 404


def test_a_six_digit_confirmation_code_in_the_url_returns_404(client, conn):
    client.post("/book", data=valid_form())
    code = confirmed_rows(conn)[0]["confirmation_code"]

    response = client.get(f"/bookings/{code}")
    assert response.status_code == 404
    assert "Ana Ruiz" not in response.get_data(as_text=True)
    assert "555 010 2201" not in response.get_data(as_text=True)


@pytest.mark.parametrize("token", ["", "short", "x" * 31, "x" * 33, " " * 32])
def test_any_invalid_token_returns_404_without_guest_details(client, token):
    response = client.get(f"/bookings/{token}")
    assert response.status_code == 404
    body = response.get_data(as_text=True)
    assert "Ana Ruiz" not in body


# --- the race -------------------------------------------------------------


def test_a_second_submission_for_a_taken_slot_is_rejected(client, conn):
    first = client.post("/book", data=valid_form())
    assert first.status_code == 302

    second = client.post("/book", data=valid_form(guest_name="Bo Liang"))
    assert second.status_code in (409, 422)
    assert "just taken, please pick another" in second.get_data(as_text=True)

    rows = confirmed_rows(conn)
    assert len(rows) == 1
    assert rows[0]["guest_name"] == "Ana Ruiz"


def test_the_database_not_the_check_decides_the_race(client, conn):
    """A Booking confirmed after validation still cannot double-book the Slot."""
    from app import booking

    values = booking.validate_submission(conn, valid_form())
    tables.insert_booking(
        conn,
        field_id=1,
        booking_date=TOMORROW,
        slot_start_hour=16,
        guest_name="Racer",
        guest_phone="555 010 9999",
        guest_email=None,
        guest_notes=None,
        price=100,
        confirmation_code="000001",
        access_token="a" * 32,
    )

    with pytest.raises(booking.SlotTaken):
        booking.create_booking(conn, values)
    assert len(confirmed_rows(conn)) == 1


# --- validation -----------------------------------------------------------


@pytest.mark.parametrize(
    "overrides, message",
    [
        ({"guest_name": ""}, "enter your name"),
        ({"guest_name": "   "}, "enter your name"),
        ({"guest_phone": ""}, "phone number"),
        ({"guest_phone": "abc"}, "Phone numbers may contain"),
        ({"guest_phone": "12345"}, "7 to 15 digits"),
        ({"guest_phone": "+" + "9" * 16}, "7 to 15 digits"),
        ({"guest_email": "not-an-email"}, "email address like"),
        ({"guest_email": "a@b"}, "email address like"),
        ({"guest_notes": "x" * 501}, "500 characters or fewer"),
        ({"booking_date": "1999-01-01"}, "Bookings are taken for"),
        ({"booking_date": "in-a-month"}, "Bookings are taken for"),
        ({"field_id": "99"}, "does not exist"),
        ({"slot_start_hour": "9"}, "choose a Slot"),
    ],
)
def test_validation_rejects_with_a_message_the_guest_can_act_on(
    client, conn, overrides, message
):
    response = client.post("/book", data=valid_form(**overrides))

    assert response.status_code == 422
    body = response.get_data(as_text=True)
    assert message in body
    assert "Please fix the highlighted items" in body
    assert confirmed_rows(conn) == ()


def test_a_date_one_day_past_the_window_is_rejected(client, conn):
    outside = datetime.date.today() + datetime.timedelta(days=31)
    response = client.post("/book", data=valid_form(booking_date=outside.isoformat()))
    assert response.status_code == 422
    assert "Bookings are taken for" in response.get_data(as_text=True)
    assert confirmed_rows(conn) == ()


def test_an_inactive_field_is_rejected(client, conn):
    db.execute(conn, "UPDATE fields SET active = 0 WHERE id = 1")
    response = client.post("/book", data=valid_form())

    assert response.status_code == 422
    assert "closed and cannot be booked" in response.get_data(as_text=True)
    assert confirmed_rows(conn) == ()


def test_a_blocked_slot_is_rejected(client, conn):
    db.execute(
        conn,
        "INSERT INTO blocks (field_id, block_date, slot_start_hour, note) "
        "VALUES (1, %s, 16, 'Resurfacing')",
        (TOMORROW,),
    )
    response = client.post("/book", data=valid_form())

    assert response.status_code == 422
    body = response.get_data(as_text=True)
    assert "unavailable" in body
    assert "closed that Slot" in body
    assert "just taken" not in body
    assert confirmed_rows(conn) == ()


def test_a_past_slot_on_today_is_rejected(client, conn):
    today = datetime.date.today()
    response = client.post(
        "/book", data=valid_form(booking_date=today.isoformat(), slot_start_hour="8")
    )

    assert response.status_code == 422
    body = response.get_data(as_text=True)
    assert "already started" in body
    assert confirmed_rows(conn) == ()


def test_a_rejected_form_keeps_what_the_guest_typed(client):
    response = client.post(
        "/book",
        data=valid_form(guest_name="", guest_email="ana@example.com"),
    )
    body = response.get_data(as_text=True)
    assert "ana@example.com" in body
    assert "555 010 2201" in body
    assert "16:00–18:00" in body


def test_the_form_is_never_a_server_error(client, conn):
    """Garbage in every field still yields a message, not a 500."""
    response = client.post(
        "/book",
        data={
            "booking_date": "\x00",
            "field_id": "abc",
            "slot_start_hour": "-1",
            "guest_name": "x" * 5000,
            "guest_phone": "<script>",
            "guest_email": "%%%",
            "guest_notes": "y" * 5000,
        },
    )
    assert response.status_code == 422
    assert confirmed_rows(conn) == ()


def bands_price(day, start_hour):
    prices = {"discount": 40, "low": 60, "mid": 80, "high": 100}
    return prices[bands.band_for(day, start_hour)]
