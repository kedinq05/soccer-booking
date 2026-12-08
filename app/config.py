# -*- encoding: utf-8 -*-
"""
Copyright (c) 2019 - present AppSeed.us
"""

import os
from urllib.parse import unquote, urlparse

# Grabs the folder where the script runs.
basedir = os.path.abspath(os.path.dirname(__file__))
project_root = os.path.dirname(basedir)

# Database settings have defaults in code. Credentials do not: the Admin
# password hash and the session secret are required and come from .env, copied
# from .env.example. See docs/defects.md D1.
DEFAULT_DATABASE_URL = "mysql+pymysql://park:park@127.0.0.1:3307/soccer_booking"
DEFAULT_TEST_DATABASE_URL = (
    "mysql+pymysql://park:park@127.0.0.1:3307/soccer_booking_test"
)

REQUIRED_SETTINGS = ("ADMIN_PASSWORD_HASH", "SESSION_SECRET")
ENV_FILE = os.path.join(project_root, ".env")


class ConfigError(RuntimeError):
    """A required setting is missing."""


def _unquote_value(value):
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        return value[1:-1]
    return value


def load_env_file(path=ENV_FILE):
    """
    Load KEY=VALUE pairs from .env into the environment.

    Existing environment variables win, so a real environment always overrides
    the file. A missing file is not an error here; validate() reports the
    missing settings.
    """
    if not os.path.isfile(path):
        return

    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            name, value = line.split("=", 1)
            name = name.strip()
            if name:
                os.environ.setdefault(name, _unquote_value(value.strip()))


load_env_file()

DATABASE_URL = os.environ.get("DATABASE_URL", DEFAULT_DATABASE_URL)
TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", DEFAULT_TEST_DATABASE_URL)
ADMIN_PASSWORD_HASH = os.environ.get("ADMIN_PASSWORD_HASH")
SESSION_SECRET = os.environ.get("SESSION_SECRET")
ADMIN_SESSION_IDLE_MINUTES = int(
    os.environ.get("ADMIN_SESSION_IDLE_MINUTES", "30")
)


def validate(env=None):
    """Raise ConfigError naming every required setting that is missing."""
    env = os.environ if env is None else env
    missing = [name for name in REQUIRED_SETTINGS if not env.get(name)]
    if missing:
        raise ConfigError(
            "missing required setting(s): "
            + ", ".join(missing)
            + ". Copy .env.example to .env and fill them in; see the README."
        )


def parse_database_url(url):
    """
    Split a MySQL URL into kwargs for pymysql.connect.

    The URL carries the sqlalchemy driver prefix by convention; pymysql wants
    plain host, port, user, password and database.
    """
    parsed = urlparse(url)
    if parsed.scheme not in ("mysql", "mysql+pymysql"):
        raise ValueError(f"unsupported database URL scheme: {parsed.scheme!r}")

    return {
        "host": parsed.hostname or "127.0.0.1",
        "port": parsed.port or 3306,
        "user": unquote(parsed.username) if parsed.username else "",
        "password": unquote(parsed.password) if parsed.password else "",
        "database": parsed.path.lstrip("/"),
        "charset": "utf8mb4",
        "autocommit": True,
        # Pin the session zone to the one compose.yaml gives the server (defect
        # D5), so a server left on UTC — an existing volume keeps its old
        # setting until it is rebuilt — still agrees with the app about today.
        # A named zone, not an offset, so daylight saving is handled.
        "init_command": "SET time_zone = 'America/New_York'",
    }
