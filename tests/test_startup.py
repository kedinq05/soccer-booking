"""The startup schema check: a stale database stops the app with a clear message.

Real MySQL, as everywhere else in this suite. The check reads
information_schema, so an expectation that names a table the schema does not
have reproduces exactly what a volume built from an older db/schema.sql looks
like.
"""

import re

import pytest

from app import db


def declared_tables():
    """The table names db/schema.sql creates, read from the file itself."""
    with open(db.SCHEMA_PATH, encoding="utf-8") as handle:
        sql = handle.read()
    return re.findall(r"CREATE TABLE (\w+)", sql)


def test_the_check_covers_every_table_schema_sql_creates():
    assert set(db.EXPECTED_TABLES) == set(declared_tables())
    assert "admin_login_attempts" in db.EXPECTED_TABLES


def test_present_tables_reads_the_connected_schema(connection):
    assert set(db.EXPECTED_TABLES) <= db.present_tables(connection)


def test_no_missing_tables_when_the_database_is_current(connection):
    assert db.missing_tables(connection) == []
    db.check_schema(connection)


def test_a_missing_table_is_named(connection):
    with pytest.raises(db.SchemaMismatch) as raised:
        db.check_schema(connection, expected=("fields", "ghost_table"))

    assert str(raised.value) == "ghost_table"


def test_every_missing_table_is_named(connection):
    with pytest.raises(db.SchemaMismatch) as raised:
        db.check_schema(connection, expected=("ghosts", "phantoms", "fields"))

    assert "ghosts" in str(raised.value)
    assert "phantoms" in str(raised.value)
    assert "fields" not in str(raised.value)


def test_the_startup_message_names_the_table_and_the_rebuild_command():
    message = db.schema_mismatch_message(db.SchemaMismatch("admin_login_attempts"))

    assert "admin_login_attempts" in message
    assert "docker compose down -v && docker compose up -d" in message


def test_verify_startup_schema_passes_against_the_current_database():
    db.verify_startup_schema()


def test_verify_startup_schema_raises_on_a_stale_table_list(test_url):
    with pytest.raises(db.SchemaMismatch) as raised:
        db.verify_startup_schema(expected=("fields", "admin_login_attempts", "gone"))

    assert "gone" in str(raised.value)


def test_the_startup_check_stops_with_the_rebuild_command(monkeypatch):
    from app import startup

    def stale(*args, **kwargs):
        raise db.SchemaMismatch("admin_login_attempts")

    monkeypatch.setattr(db, "verify_startup_schema", stale)

    with pytest.raises(SystemExit) as raised:
        startup.run()

    message = str(raised.value)
    assert "admin_login_attempts" in message
    assert "docker compose down -v && docker compose up -d" in message

