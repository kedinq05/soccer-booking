# -*- encoding: utf-8 -*-
"""
Thin pymysql helpers. Plain SQL, no ORM; db/schema.sql is the source of truth.
"""

import re

import pymysql

from app import config

# Paths to the SQL files, resolved from the project root.
SCHEMA_PATH = f"{config.project_root}/db/schema.sql"
SEED_PATH = f"{config.project_root}/db/seed.sql"

# Every table the application reads or writes. Docker runs db/schema.sql only
# when it creates an empty volume, so a schema change needs a rebuild.
EXPECTED_TABLES = (
    "fields",
    "rates",
    "bookings",
    "blocks",
    "admin_login_attempts",
)


class SchemaMismatch(RuntimeError):
    """The database is reachable but does not have the tables the app needs."""


# Docker runs db/schema.sql only when it creates an empty volume.
REBUILD_COMMAND = "docker compose down -v && docker compose up -d"


def schema_mismatch_message(error):
    """The startup message for a database that predates db/schema.sql."""
    return (
        f"the database is missing the table(s) {error}. "
        "Docker runs db/schema.sql only when it creates an empty volume, so a "
        "change to db/schema.sql needs a rebuild. Run: " + REBUILD_COMMAND
    )


def connect(url=None, database=True):
    """
    Open a connection. With database=False the connection has no schema
    selected, which is what creating or dropping a schema needs.
    """
    kwargs = config.parse_database_url(url or config.DATABASE_URL)
    if not database:
        kwargs.pop("database")
    return pymysql.connect(**kwargs)


def split_statements(sql):
    """Strip -- comments and split a script into individual statements."""
    without_comments = re.sub(r"--[^\n]*", "", sql)
    return [part.strip() for part in without_comments.split(";") if part.strip()]


def run_script(connection, sql):
    """Execute every statement in a script, in order."""
    with connection.cursor() as cursor:
        for statement in split_statements(sql):
            cursor.execute(statement)


def apply_schema(connection, database_name, schema_path=SCHEMA_PATH):
    """
    Build a schema from db/schema.sql, with the database name overridden.

    schema.sql names soccer_booking throughout; the test harness passes
    soccer_booking_test so the development schema is never dropped.
    """
    with open(schema_path, encoding="utf-8") as handle:
        sql = handle.read()
    sql = re.sub(r"\bsoccer_booking\b", database_name, sql)
    run_script(connection, sql)


def fetch_all(connection, sql, params=None):
    with connection.cursor(pymysql.cursors.DictCursor) as cursor:
        cursor.execute(sql, params or ())
        return cursor.fetchall()


def fetch_one(connection, sql, params=None):
    with connection.cursor(pymysql.cursors.DictCursor) as cursor:
        cursor.execute(sql, params or ())
        return cursor.fetchone()


def execute(connection, sql, params=None):
    """Run a statement and return the affected row count."""
    with connection.cursor() as cursor:
        return cursor.execute(sql, params or ())


def present_tables(connection):
    """The base tables that exist in the connection's schema."""
    rows = fetch_all(
        connection,
        "SELECT table_name AS name FROM information_schema.tables "
        "WHERE table_schema = DATABASE() AND table_type = 'BASE TABLE'",
    )
    return {row["name"] for row in rows}


def missing_tables(connection, expected=None):
    """Which of `expected` the database does not have, in declaration order."""
    present = present_tables(connection)
    return [name for name in (expected or EXPECTED_TABLES) if name not in present]


def check_schema(connection, expected=None):
    """
    Raise SchemaMismatch unless every table the app needs exists.

    The message names each missing table, because a database that predates
    db/schema.sql routinely lacks more than one.
    """
    missing = missing_tables(connection, expected)
    if missing:
        raise SchemaMismatch(", ".join(missing))


def verify_startup_schema(url=None, expected=None):
    """
    Prove the running database was built from the current db/schema.sql.

    Docker runs db/schema.sql only when it creates an empty volume, so a table
    added to the file is absent from a database that was created before it.
    Checking at startup turns that into one clear message instead of a 500 on
    the first request that touches the new table. An unreachable database is
    not this check's business; it fails loudly when the first request connects.
    """
    connection = connect(url)
    try:
        check_schema(connection, expected)
    finally:
        connection.close()
