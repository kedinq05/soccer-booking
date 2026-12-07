"""Admin sign-in, the single guard, logout and idle expiry, through HTTP.

The suite runs against the real test database, so a rejected sign-in really is
written to admin_login_attempts and a successful one really leaves a session.
"""

import datetime

import pytest
from werkzeug.security import generate_password_hash

from app import admin_auth, app, config, db, park

PASSWORD = "shared-park-password"


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("ADMIN_PASSWORD_HASH", generate_password_hash(PASSWORD))
    monkeypatch.setenv("SESSION_SECRET", "test-only-session-secret")
    monkeypatch.setattr(config, "ADMIN_PASSWORD_HASH", generate_password_hash(PASSWORD))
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
        db.execute(connection, "TRUNCATE TABLE admin_login_attempts")
        yield connection
    finally:
        connection.close()


def sign_in(client, password=PASSWORD):
    return client.post("/admin/login", data={"password": password})


def test_login_page_is_a_password_form_without_guest_controls(client):
    response = client.get("/admin/login")
    assert response.status_code == 200

    body = response.get_data(as_text=True)
    assert 'type="password"' in body
    assert 'action="/admin/login"' in body
    assert "Book a Slot" not in body
    assert "/book?" not in body


def test_correct_password_signs_in_and_lands_on_an_admin_page(client, conn):
    response = sign_in(client)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/admin")

    body = client.get("/admin").get_data(as_text=True)
    assert "Admin" in body
    assert "Sign out" in body
    assert "rejected" in body.lower()


def test_wrong_password_fails_with_a_message_and_does_not_authenticate(client, conn):
    response = sign_in(client, "not-the-password")
    assert response.status_code == 401
    assert "not accepted" in response.get_data(as_text=True)

    denied = client.get("/admin")
    assert denied.status_code == 302
    assert denied.headers["Location"].startswith("/admin/login")


def test_a_guest_session_holding_a_booking_cookie_gains_nothing(client, conn):
    client.set_cookie("session", "guest-session-value")
    client.set_cookie("booking_access", "some-booking-token")

    response = client.get("/admin")
    assert response.status_code == 302
    assert response.headers["Location"].startswith("/admin/login")


def test_a_forged_session_key_is_not_trusted(client, conn):
    with client.session_transaction() as session:
        session["admin"] = "yes"
        session["admin_last_seen"] = "0"

    response = client.get("/admin")
    assert response.status_code == 302
    assert response.headers["Location"].startswith("/admin/login")


def test_unauthenticated_admin_routes_redirect_to_login(client):
    for method, path in (
        ("get", "/admin"),
        ("post", "/admin/logout"),
    ):
        response = getattr(client, method)(path)
        if path == "/admin/logout":
            # The one Admin route that only clears state; it sends you to login.
            assert response.status_code == 302
            assert response.headers["Location"].startswith("/admin/login")
            continue
        assert response.status_code == 302, path
        assert response.headers["Location"].startswith("/admin/login"), path


def test_logout_revokes_access_immediately(client, conn):
    sign_in(client)
    assert client.get("/admin").status_code == 200

    response = client.post("/admin/logout")
    assert response.status_code == 302

    denied = client.get("/admin")
    assert denied.status_code == 302
    assert denied.headers["Location"].startswith("/admin/login")


def test_every_admin_page_tells_the_browser_to_keep_no_copy(client, conn):
    """Back after signing out must not re-show Guest details from the cache."""
    sign_in(client)
    tomorrow = park.default_date().isoformat()

    pages = [
        client.get("/admin"),
        client.get("/admin/bookings"),
        client.get(f"/admin/bookings?date={tomorrow}"),
        client.get("/admin/bookings?q=5550102201"),
        client.post("/admin/logout"),
        client.get("/admin/login"),
        client.post("/admin/login", data={"password": "not-the-password"}),
    ]

    for response in pages:
        assert response.headers["Cache-Control"] == "no-store", response.request.path
        assert response.headers["Pragma"] == "no-cache", response.request.path
        assert response.headers["Expires"] == "0", response.request.path


def test_a_guest_page_keeps_no_such_headers(client, conn):
    """The headers are the Admin's alone; Guest pages are unaffected."""
    response = client.get("/")
    assert response.headers.get("Pragma") is None
    assert response.headers.get("Expires") is None


def test_session_expires_after_the_idle_period(client, conn, monkeypatch):
    sign_in(client)
    assert client.get("/admin").status_code == 200

    later = datetime.datetime.now() + datetime.timedelta(minutes=31)
    monkeypatch.setattr(admin_auth.time, "time", lambda: later.timestamp())

    response = client.get("/admin")
    assert response.status_code == 302
    assert response.headers["Location"].startswith("/admin/login")


def test_activity_within_the_idle_period_keeps_the_session(client, conn, monkeypatch):
    sign_in(client)

    later = datetime.datetime.now() + datetime.timedelta(minutes=20)
    monkeypatch.setattr(admin_auth.time, "time", lambda: later.timestamp())

    assert client.get("/admin").status_code == 200


def test_failed_attempts_are_recorded_with_a_timestamp_and_shown(client, conn):
    sign_in(client, "guess-one")
    sign_in(client, "guess-two")

    rows = db.fetch_all(conn, "SELECT attempted_at FROM admin_login_attempts")
    assert len(rows) == 2
    assert all(isinstance(row["attempted_at"], datetime.datetime) for row in rows)

    sign_in(client)
    body = client.get("/admin").get_data(as_text=True)
    assert "2 rejected attempts" in body
    assert rows[0]["attempted_at"].strftime("%d %b %Y %H:%M") in body


def test_rejected_attempts_are_not_visible_without_signing_in(client, conn):
    sign_in(client, "guess-one")

    response = client.get("/admin")
    assert response.status_code == 302
    assert "rejected" not in response.get_data(as_text=True)
