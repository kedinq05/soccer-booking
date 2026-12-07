"""The grid page through Flask's test client, against the real test database."""

import datetime

import pytest

from app import app, park


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("ADMIN_PASSWORD_HASH", "pbkdf2:sha256:600000$test$test")
    monkeypatch.setenv("SESSION_SECRET", "test-only-session-secret")
    app.config.update(TESTING=True)
    with app.test_client() as test_client:
        yield test_client


def test_root_shows_tomorrow_by_default(client):
    response = client.get("/")
    assert response.status_code == 200

    body = response.get_data(as_text=True)
    assert park.default_date().strftime("%A %d %B %Y") in body


def test_root_names_the_park_and_its_opening_hours(client):
    body = client.get("/").get_data(as_text=True)
    assert park.PARK_NAME in body
    assert "08:00–22:00" in body


def test_root_has_a_column_per_active_field_and_seven_slot_rows(client):
    body = client.get("/").get_data(as_text=True)
    for name in ("North Field", "South Field", "East Field", "West Field"):
        assert name in body
    for label in (
        "08:00–10:00", "10:00–12:00", "12:00–14:00", "14:00–16:00",
        "16:00–18:00", "18:00–20:00", "20:00–22:00",
    ):
        assert label in body


def test_available_cells_show_a_price(client):
    tomorrow = park.default_date()
    body = client.get("/").get_data(as_text=True)
    assert tomorrow.strftime("%A %d %B %Y") in body
    assert "$40" in body or "$60" in body or "$80" in body or "$100" in body


def test_date_picker_covers_today_through_thirty_days(client):
    body = client.get("/").get_data(as_text=True)
    first, last = park.booking_window()
    assert f'min="{first.isoformat()}"' in body
    assert f'max="{last.isoformat()}"' in body


def test_a_chosen_date_is_shown(client):
    chosen = park.default_date() + datetime.timedelta(days=3)
    response = client.get(f"/?date={chosen.isoformat()}")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert chosen.strftime("%A %d %B %Y") in body
    assert f'value="{chosen.isoformat()}"' in body


def test_today_is_bookable(client):
    today = datetime.date.today()
    response = client.get(f"/?date={today.isoformat()}")
    assert response.status_code == 200
    assert today.strftime("%A %d %B %Y") in response.get_data(as_text=True)


@pytest.mark.parametrize("offset", [-1, 31, 400])
def test_a_date_outside_the_window_is_rejected_not_clamped(client, offset):
    outside = datetime.date.today() + datetime.timedelta(days=offset)
    response = client.get(f"/?date={outside.isoformat()}")

    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "is not a date the park takes bookings for" in body
    assert park.default_date().strftime("%A %d %B %Y") in body


def test_a_malformed_date_is_rejected(client):
    response = client.get("/?date=not-a-date")
    assert response.status_code == 200
    assert "is not a date the park takes bookings for" in (
        response.get_data(as_text=True)
    )
