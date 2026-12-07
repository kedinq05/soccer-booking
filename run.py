# -*- encoding: utf-8 -*-
"""
Copyright (c) 2019 - present AppSeed.us
"""

# The startup checks live in one place so gunicorn (Procfile, Dockerfile) and
# `flask run` take the same path: required settings first, then proof that the
# running database has every table db/schema.sql declares.
from app import startup  # noqa: F401  (runs the checks on import)

from app import app
