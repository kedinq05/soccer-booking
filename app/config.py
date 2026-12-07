# -*- encoding: utf-8 -*-
"""
Copyright (c) 2019 - present AppSeed.us
"""

import os
from urllib.parse import unquote, urlparse

# Grabs the folder where the script runs.
basedir = os.path.abspath(os.path.dirname(__file__))
project_root = os.path.dirname(basedir)

# Every value below comes from the environment with a documented default; see
# .env.example, which also records that the default Admin password must change.

DEFAULT_DATABASE_URL = "mysql+pymysql://park:park@127.0.0.1:3307/soccer_booking"
DEFAULT_TEST_DATABASE_URL = (
    "mysql+pymysql://park:park@127.0.0.1:3307/soccer_booking_test"
)

# The werkzeug hash of "parkadmin".
DEFAULT_ADMIN_PASSWORD_HASH = (
    "pbkdf2:sha256:600000$QdJcVGLgtzzvABmn$"
    "1f5a82a7619db5a27cdc154c490f1335bad7c901655e91c7fc78400e9e4f4be1"
)

DATABASE_URL = os.environ.get("DATABASE_URL", DEFAULT_DATABASE_URL)
TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", DEFAULT_TEST_DATABASE_URL)
ADMIN_PASSWORD_HASH = os.environ.get(
    "ADMIN_PASSWORD_HASH", DEFAULT_ADMIN_PASSWORD_HASH
)
SESSION_SECRET = os.environ.get("SESSION_SECRET", "change-me-to-a-long-random-string")
ADMIN_SESSION_IDLE_MINUTES = int(
    os.environ.get("ADMIN_SESSION_IDLE_MINUTES", "30")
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
    }
