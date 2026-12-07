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
