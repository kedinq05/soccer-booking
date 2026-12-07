# -*- encoding: utf-8 -*-
"""
Copyright (c) 2019 - present AppSeed.us
"""

from app import config

try:
    config.validate()
except config.ConfigError as error:
    raise SystemExit(f"Soccer booking cannot start: {error}")

from app import app
