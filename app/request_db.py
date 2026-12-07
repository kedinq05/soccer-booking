# -*- encoding: utf-8 -*-
"""
View helpers that need the request's database connection.
"""

from flask import g

from app import config, db


def get_connection():
    """One connection per request, closed when the request ends."""
    if "db_connection" not in g:
        g.db_connection = db.connect(config.DATABASE_URL)
    return g.db_connection


def close_connection(exception=None):
    connection = g.pop("db_connection", None)
    if connection is not None:
        connection.close()
