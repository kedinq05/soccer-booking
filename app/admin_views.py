"""Admin pages. Every route here sits behind require_admin except sign-in."""

from flask import current_app, redirect, render_template, request, url_for

from app import admin_auth, app, park, request_db


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    """The shared credential's only way in. No Guest controls appear here."""
    message = None
    target = request.values.get("next", "")

    if request.method == "POST":
        if admin_auth.verify(request.form.get("password")):
            admin_auth.sign_in()
            return redirect(_safe_next(target))
        admin_auth.record_attempt(request_db.get_connection())
        message = "That password was not accepted. Check it and try again."

    return (
        render_template(
            "admin/login.html",
            park_name=park.PARK_NAME,
            message=message,
            next=target,
        ),
        401 if message else 200,
    )


@app.route("/admin/logout", methods=["POST"])
def admin_logout():
    """Clear the Admin session key; the next request needs the password again."""
    admin_auth.sign_out()
    return redirect(url_for("admin_login"))


@app.route("/admin")
@admin_auth.require_admin
def admin_grid():
    """The page an Admin lands on after signing in."""
    return render_template(
        "admin/index.html",
        park_name=park.PARK_NAME,
        opening_hours=park.opening_hours_label(),
        attempts=admin_auth.recent_attempts(request_db.get_connection()),
        idle_minutes=current_app.config["ADMIN_SESSION_IDLE_MINUTES"],
    )


def _safe_next(target):
    """Only same-site Admin paths are followed after signing in."""
    target = (target or "").rstrip("?")
    if target == "/admin" or target.startswith("/admin/"):
        if not target.startswith("/admin/login"):
            return target
    return url_for("admin_grid")
