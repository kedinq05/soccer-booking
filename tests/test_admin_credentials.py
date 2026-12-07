"""Reading the Admin credential: a missing or malformed hash fails closed.

The suite supplies a throwaway hash in conftest.py; these tests replace it to
prove the app refuses every password when configuration is wrong or absent.
"""

import datetime

import pytest

from app import admin_auth, config, db


def test_verify_returns_false_when_no_hash_is_configured(monkeypatch):
    monkeypatch.setattr(config, "ADMIN_PASSWORD_HASH", None)
    assert admin_auth.verify("any-password") is False


def test_a_malformed_hash_matches_nothing(monkeypatch):
    monkeypatch.setattr(config, "ADMIN_PASSWORD_HASH", "not-a-werkzeug-hash")
    assert admin_auth.verify("any-password") is False


def test_a_wrong_password_matches_nothing(monkeypatch):
    from werkzeug.security import generate_password_hash

    monkeypatch.setattr(
        config, "ADMIN_PASSWORD_HASH", generate_password_hash("right-password")
    )
    assert admin_auth.verify("wrong-password") is False
    assert admin_auth.verify("right-password") is True


def test_recorded_attempts_carry_a_timestamp(connection):
    db.execute(connection, "TRUNCATE TABLE admin_login_attempts")
    admin_auth.record_attempt(connection)

    rows = db.fetch_all(connection, "SELECT attempted_at FROM admin_login_attempts")
    assert len(rows) == 1
    assert rows[0]["attempted_at"] is not None


def test_recent_attempts_returns_newest_first(connection):
    db.execute(connection, "TRUNCATE TABLE admin_login_attempts")
    now = datetime.datetime.now().replace(microsecond=0)
    admin_auth.record_attempt(connection, when=now - datetime.timedelta(hours=2))
    admin_auth.record_attempt(connection, when=now)

    attempts = admin_auth.recent_attempts(connection)
    assert attempts == sorted(attempts, reverse=True)
