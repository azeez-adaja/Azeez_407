"""Security helpers: password hashing, login/role checks, audit log."""
from functools import wraps

import bcrypt
from flask import flash, g, redirect, render_template, request, url_for

import db

BCRYPT_ROUNDS = 12


# ---------- Password hashing (bcrypt) ----------
def hash_password(password):
    """One-way hash with a random salt. The real password is never stored."""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(BCRYPT_ROUNDS)).decode("utf-8")


def verify_password(password, stored_hash):
    try:
        return bcrypt.checkpw(password.encode("utf-8"), stored_hash.encode("utf-8"))
    except ValueError:
        return False


# Compared against when an email does not exist, so the response time does not reveal
# which emails are registered.
DUMMY_HASH = hash_password("not-a-real-password")


# ---------- Audit log ----------
def audit(action, detail=None, user_id=None):
    """Record a security event in the audit_log table. Never crashes the request."""
    try:
        uid = user_id if user_id is not None else (g.user["id"] if g.get("user") else None)
        db.execute(
            "INSERT INTO audit_log (user_id, action, detail, ip) VALUES (%s, %s, %s, %s)",
            (uid, action, (str(detail)[:255] if detail else None), request.remote_addr),
        )
    except Exception:  # noqa: BLE001 - logging must never break the page
        pass


# ---------- Access control ----------
def login_required(view):
    """Only logged-in users may continue."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not g.get("user"):
            flash("Please log in to continue.", "error")
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapper


def role_required(*roles):
    """Role-based access control: only the listed roles may continue (checked on the server)."""
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if not g.get("user"):
                return redirect(url_for("auth.login"))
            if g.user["role"] not in roles:
                audit("access_denied", f"{request.method} {request.path}")
                return render_template(
                    "error.html", code=403, title="Forbidden",
                    message="You do not have permission to view this page.",
                ), 403
            return view(*args, **kwargs)
        return wrapper
    return decorator


def can_access_course(course_id):
    """Admins can open any course; students only the courses they enrolled in."""
    if g.user["role"] == "admin":
        return True
    row = db.query(
        "SELECT id FROM enrollments WHERE user_id = %s AND course_id = %s",
        (g.user["id"], course_id), one=True,
    )
    return row is not None
