"""Admin authentication: one shared credential, one session key, idle expiry.

Admin rights never come from the presence of a cookie. A request is Admin only
when the signed session carries ADMIN_SESSION_KEY together with a last-seen
timestamp inside the idle window, and that session is signed with
SESSION_SECRET, so a Guest cookie cannot be edited into an Admin one.
"""

import datetime
import time
from functools import wraps

from flask import current_app, redirect, request, session, url_for
from werkzeug.security import check_password_hash

from app import config, db

ADMIN_SESSION_KEY = "admin"
LAST_SEEN_KEY = "admin_last_seen"


def idle_minutes():
    """How long a session may sit idle, from the app's configuration."""
    return current_app.config.get(
        "ADMIN_SESSION_IDLE_MINUTES", config.ADMIN_SESSION_IDLE_MINUTES
    )


def record_attempt(connection, when=None):
    """Remember one rejected sign-in. Only the time is kept, never the guess."""
    db.execute(
        connection,
        "INSERT INTO admin_login_attempts (attempted_at) VALUES (%s)",
        (when or datetime.datetime.now().replace(microsecond=0),),
    )


def recent_attempts(connection, hours=24):
    """Rejected sign-ins from the last `hours`, newest first."""
    rows = db.fetch_all(
        connection,
        "SELECT attempted_at FROM admin_login_attempts "
        "WHERE attempted_at >= %s ORDER BY attempted_at DESC",
        (datetime.datetime.now() - datetime.timedelta(hours=hours),),
    )
    return [row["attempted_at"] for row in rows]


def verify(password):
    """True when `password` matches the hash in configuration."""
    if not config.ADMIN_PASSWORD_HASH:
        # No credential configured means no password can be right.
        return False
    try:
        return check_password_hash(config.ADMIN_PASSWORD_HASH, password or "")
    except (ValueError, TypeError):
        # A malformed hash fails closed rather than raising.
        return False


def sign_in():
    """Mark this browser's session as Admin and start its idle clock."""
    session.clear()
    session.permanent = True
    session[ADMIN_SESSION_KEY] = True
    session[LAST_SEEN_KEY] = int(time.time())


def sign_out():
    """Drop the Admin key, so the next request needs the password again."""
    session.clear()


def _idle_seconds(now=None):
    last_seen = session.get(LAST_SEEN_KEY)
    if not isinstance(last_seen, int):
        return None
    return (now or int(time.time())) - last_seen


def is_signed_in(now=None):
    """True when the session carries the Admin key and has not gone idle."""
    if not session.get(ADMIN_SESSION_KEY):
        return False

    idle = _idle_seconds(now)
    if idle is None or idle < 0:
        sign_out()
        return False
    if idle > idle_minutes() * 60:
        sign_out()
        return False
    return True


def touch(now=None):
    """Extend the idle clock after an Admin request."""
    session[LAST_SEEN_KEY] = now or int(time.time())


def require_admin(view):
    """
    The one guard every Admin route uses.

    A request without a live Admin session is redirected to the login page and
    comes back to the same URL afterwards; nothing Admin-only is rendered.
    """

    @wraps(view)
    def wrapped(*args, **kwargs):
        if not is_signed_in():
            target = request.full_path if request.query_string else request.path
            return redirect(url_for("admin_login", next=target))
        touch()
        return view(*args, **kwargs)

    return wrapped
