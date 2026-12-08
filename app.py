"""LearnSecure LMS: application setup (security configuration lives here)."""
import logging
import os
import sys
from logging.handlers import RotatingFileHandler

from dotenv import load_dotenv

load_dotenv()  # read the .env file BEFORE anything else uses the settings

from datetime import timedelta  # noqa: E402

from flask import Flask, g, redirect, render_template, request, session  # noqa: E402
from flask_wtf.csrf import CSRFError  # noqa: E402
from werkzeug.middleware.proxy_fix import ProxyFix  # noqa: E402

import db  # noqa: E402
from extensions import csrf, limiter  # noqa: E402

IS_PROD = os.getenv("APP_ENV", "development") == "production"

# ---- Fail fast on unsafe configuration ------------------------------------
SECRET_KEY = os.getenv("SECRET_KEY", "")
if len(SECRET_KEY) < 32:
    sys.exit("SECRET_KEY is missing or shorter than 32 characters. See .env.example.")

app = Flask(__name__)
app.config.update(
    SECRET_KEY=SECRET_KEY,
    # --- Session cookie protection ---
    SESSION_COOKIE_NAME="lms_session",
    SESSION_COOKIE_HTTPONLY=True,        # JavaScript cannot read the cookie (limits XSS damage)
    SESSION_COOKIE_SAMESITE="Lax",       # browser will not send it on cross-site POSTs (CSRF defence)
    SESSION_COOKIE_SECURE=IS_PROD,       # HTTPS only in production
    PERMANENT_SESSION_LIFETIME=timedelta(minutes=30),  # idle timeout (refreshed on each request)
    MAX_CONTENT_LENGTH=32 * 1024,        # reject huge request bodies
    WTF_CSRF_TIME_LIMIT=None,            # CSRF token lasts as long as the session
    RATELIMIT_STORAGE_URI="memory://",
)

if IS_PROD:
    # We are behind Nginx / a hosting proxy that terminates HTTPS.
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

csrf.init_app(app)
limiter.init_app(app)
app.teardown_appcontext(db.close_db)

# ---- Logging (errors keep their details on the server only) ----------------
LOG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")
os.makedirs(LOG_DIR, exist_ok=True)

error_handler = RotatingFileHandler(os.path.join(LOG_DIR, "error.log"), maxBytes=1_000_000, backupCount=5)
error_handler.setLevel(logging.ERROR)
error_handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
app.logger.addHandler(error_handler)

access_log = logging.getLogger("access")
access_log.setLevel(logging.INFO)
access_log.addHandler(RotatingFileHandler(os.path.join(LOG_DIR, "access.log"), maxBytes=1_000_000, backupCount=5))


# ---- Per-request hooks ------------------------------------------------------
@app.before_request
def force_https_and_load_user():
    if IS_PROD and not request.is_secure:
        return redirect(request.url.replace("http://", "https://", 1), code=301)

    g.user = None
    if request.endpoint == "static":
        return
    user_id = session.get("user_id")
    if user_id:
        # The role is read from the database on EVERY request, so a role change or
        # a deleted account takes effect immediately.
        g.user = db.query(
            "SELECT id, full_name, email, role FROM users WHERE id = %s", (user_id,), one=True
        )
        if g.user is None:
            session.clear()


@app.after_request
def add_security_headers(response):
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
        "object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "same-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if IS_PROD:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    if request.endpoint != "static":
        response.headers["Cache-Control"] = "no-store"  # do not keep private pages in the cache
    access_log.info("%s %s %s %s", request.remote_addr, request.method, request.path, response.status_code)
    return response


@app.context_processor
def inject_user():
    return {"current_user": g.get("user")}


@app.template_filter("thumb")
def thumb_class(category):
    """Maps a category name to one of 6 colour classes for the course card banner."""
    return f"thumb-{sum(ord(c) for c in str(category)) % 6}"


# ---- Error pages (friendly message, no technical details) -----------------
def _error(code, title, message):
    return render_template("error.html", code=code, title=title, message=message), code


@app.errorhandler(CSRFError)
def handle_csrf(_e):
    return _error(403, "Forbidden", "Invalid or missing security token. Go back, refresh the page and try again.")


@app.errorhandler(403)
def handle_403(_e):
    return _error(403, "Forbidden", "You do not have permission to view this page.")


@app.errorhandler(404)
def handle_404(_e):
    return _error(404, "Not found", "That page does not exist.")


@app.errorhandler(413)
def handle_413(_e):
    return _error(413, "Too large", "The data you sent is too large.")


@app.errorhandler(429)
def handle_429(_e):
    return _error(429, "Too many requests", "Too many attempts from your network. Please wait 15 minutes and try again.")


@app.errorhandler(Exception)
def handle_500(exc):
    from werkzeug.exceptions import HTTPException

    if isinstance(exc, HTTPException):
        return _error(exc.code, exc.name, exc.description)
    app.logger.exception("Unhandled error: %s", exc)  # full traceback goes to logs/error.log only
    return _error(500, "Server error", "Something went wrong on our side. Please try again later.")


# ---- Routes ----------------------------------------------------------------
from routes.admin import bp as admin_bp  # noqa: E402
from routes.auth import bp as auth_bp  # noqa: E402
from routes.courses import bp as courses_bp  # noqa: E402
from routes.main import bp as main_bp  # noqa: E402
from routes.profile import bp as profile_bp  # noqa: E402

for blueprint in (main_bp, auth_bp, courses_bp, profile_bp, admin_bp):
    app.register_blueprint(blueprint)

if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    print(f"LearnSecure running on http://localhost:{port} ({'production' if IS_PROD else 'development'})")
    app.run(host="127.0.0.1", port=port, debug=False)
