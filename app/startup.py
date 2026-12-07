# -*- encoding: utf-8 -*-
"""
Startup check: stop before serving requests when the running database predates
db/schema.sql.

Docker runs the initialisation scripts only when it creates an empty volume, so
a table added to db/schema.sql is absent from a database created before it, and
the first request to touch it would fail as a 500. This turns that into one
message naming the missing table and the rebuild command.

An unreachable database is not a schema problem: it is left to fail the way it
always has, when a request tries to connect.
"""

import sys

import pymysql

from app import config

try:
    config.validate()
except config.ConfigError as error:
    raise SystemExit(f"Soccer booking cannot start: {error}")

from app import db


def run():
    """
    Run the startup schema check, raising SystemExit when the app must not
    start. A function so a test can drive it without importing the app.
    """
    try:
        db.verify_startup_schema()
    except db.SchemaMismatch as error:
        raise SystemExit(
            f"Soccer booking cannot start: {db.schema_mismatch_message(error)}"
        )
    except pymysql.err.MySQLError as error:
        print(
            f"Warning: could not check the database schema at startup ({error}). "
            "The app will start, but requests needing the database will fail.",
            file=sys.stderr,
        )


run()
