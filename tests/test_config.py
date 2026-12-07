"""Configuration defaults and the database URL split, with no database needed."""

import importlib

from app import config


def reloaded(**env):
    import os
    import unittest.mock as mock

    with mock.patch.dict(os.environ, env, clear=False):
        return importlib.reload(config)


def test_defaults_are_documented_values():
    assert config.DEFAULT_DATABASE_URL.endswith("/soccer_booking")
    assert config.DEFAULT_TEST_DATABASE_URL.endswith("/soccer_booking_test")
    assert config.DEFAULT_ADMIN_PASSWORD_HASH.startswith("pbkdf2:sha256")


def test_environment_overrides_database_url():
    cfg = reloaded(DATABASE_URL="mysql+pymysql://park:secret@127.0.0.1:3307/soccer_booking")
    try:
        assert cfg.parse_database_url(cfg.DATABASE_URL)["password"] == "secret"
    finally:
        reloaded()


def test_parse_database_url_splits_the_url():
    kwargs = config.parse_database_url(
        "mysql+pymysql://park:park@127.0.0.1:3307/soccer_booking_test"
    )
    assert kwargs["host"] == "127.0.0.1"
    assert kwargs["port"] == 3307
    assert kwargs["user"] == "park"
    assert kwargs["database"] == "soccer_booking_test"


def test_parse_database_url_rejects_other_schemes():
    import pytest

    with pytest.raises(ValueError):
        config.parse_database_url("sqlite:///local.db")
