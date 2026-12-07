# -*- encoding: utf-8 -*-
"""
Copyright (c) 2019 - present AppSeed.us
"""

# Import core packages
import os

# Import Flask 
from flask import Flask

# Import configuration. Credentials come from .env and are required, so a
# missing file stops the app here instead of starting with a default password.
from app import config

# Inject Flask magic
app = Flask(__name__)
app.secret_key = config.SESSION_SECRET

# One database connection per request, released when the request ends.
from app import request_db

app.teardown_appcontext(request_db.close_connection)


# Import routing to render the pages
from app import views
