# -*- encoding: utf-8 -*-
"""
Copyright (c) 2019 - present AppSeed.us
"""

# Import core packages
import datetime
import os

# Import Flask 
from flask import Flask

# Import configuration. Credentials come from .env and are required, so a
# missing file stops the app here instead of starting with a default password.
from app import config

# Inject Flask magic
app = Flask(__name__)
app.secret_key = config.SESSION_SECRET
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
# The Admin session cookie outlives no more than its idle period.
app.config["PERMANENT_SESSION_LIFETIME"] = datetime.timedelta(
    minutes=config.ADMIN_SESSION_IDLE_MINUTES
)
app.config["ADMIN_SESSION_IDLE_MINUTES"] = config.ADMIN_SESSION_IDLE_MINUTES

# One database connection per request, released when the request ends.
from app import request_db

app.teardown_appcontext(request_db.close_connection)


# Import routing to render the pages
from app import views
from app import admin_views
