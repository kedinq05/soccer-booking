"""Configuration: database URL parsing and the required Admin credentials.

The Admin password hash and session secret have no default in code (defect D1),
so these tests cover loading them from .env and refusing to start without them.
"""

import os

import pytest

from app import config


def test_database_settings_have_defaults_with_separate_schemas():
    assert config.DEFAULT_DATABASE_URL.endswith("/soccer_booking")
    assert config.DEFAULT_TEST_DATABASE_URL.endswith("/soccer_booking_test")


def test_credentials_have_no_default_in_source():
    assert not hasattr(config, "DEFAULT_ADMIN_PASSWORD_HASH")
    assert not hasattr(config, "DEFAULT_SESSION_SECRET")

    with open(config.__file__, encoding="utf-8") as handle:
        source = handle.read()
    assert "pbkdf2:" not in source
    assert "change-me" not in source


def test_parse_database_url_splits_the_url():
    kwargs = config.parse_database_url(
        "mysql+pymysql://park:secret@127.0.0.1:3307/soccer_booking_test"
    )
    assert kwargs["host"] == "127.0.0.1"
    assert kwargs["port"] == 3307
    assert kwargs["user"] == "park"
    assert kwargs["password"] == "secret"
    assert kwargs["database"] == "soccer_booking_test"


def test_parse_database_url_rejects_other_schemes():
    with pytest.raises(ValueError):
        config.parse_database_url("sqlite:///local.db")


def test_validate_names_every_missing_setting():
    with pytest.raises(config.ConfigError) as raised:
        config.validate(env={})
    message = str(raised.value)
    assert "ADMIN_PASSWORD_HASH" in message
    assert "SESSION_SECRET" in message
    assert ".env" in message


def test_validate_names_only_the_missing_setting():
    with pytest.raises(config.ConfigError) as raised:
        config.validate(env={"ADMIN_PASSWORD_HASH": "pbkdf2:sha256:600000$x$y"})
    message = str(raised.value)
    assert "SESSION_SECRET" in message
    assert "ADMIN_PASSWORD_HASH" not in message


def test_validate_accepts_both_settings():
    config.validate(env={"ADMIN_PASSWORD_HASH": "hash", "SESSION_SECRET": "secret"})


def test_load_env_file_reads_values(tmp_path, monkeypatch):
    monkeypatch.delenv("ADMIN_PASSWORD_HASH", raising=False)
    monkeypatch.delenv("SESSION_SECRET", raising=False)

    env_file = tmp_path / ".env"
    env_file.write_text(
        "# a comment\n"
        "\n"
        "ADMIN_PASSWORD_HASH=pbkdf2:sha256:600000$abc$def\n"
        'SESSION_SECRET="quoted-secret"\n',
        encoding="utf-8",
    )
    config.load_env_file(env_file)

    assert os.environ["ADMIN_PASSWORD_HASH"] == "pbkdf2:sha256:600000$abc$def"
    assert os.environ["SESSION_SECRET"] == "quoted-secret"


def test_real_environment_wins_over_env_file(tmp_path, monkeypatch):
    monkeypatch.setenv("SESSION_SECRET", "from-the-environment")

    env_file = tmp_path / ".env"
    env_file.write_text("SESSION_SECRET=from-the-file\n", encoding="utf-8")
    config.load_env_file(env_file)

    assert os.environ["SESSION_SECRET"] == "from-the-environment"


def test_missing_env_file_is_not_an_error(tmp_path):
    config.load_env_file(tmp_path / "absent.env")
