"""Input validation: plain Python, no web framework needed (so it is easy to unit test).

Every form is validated on the SERVER. Browser checks are only a convenience.
Each validate_* function returns (clean_data, list_of_error_messages).
"""
import re

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def clean(value):
    """Remove control characters (null bytes etc.) and trim spaces."""
    return CONTROL_RE.sub("", str(value if value is not None else "")).strip()


def clean_email(value):
    return clean(value).lower()


def password_issues(pw):
    """Return a list of problems with a password. An empty list means it is acceptable."""
    pw = pw if isinstance(pw, str) else ""
    issues = []
    if len(pw) < 8:
        issues.append("Password must be at least 8 characters.")
    if len(pw.encode("utf-8")) > 72:
        issues.append("Password must be at most 72 bytes (bcrypt limit).")
    if not re.search(r"[a-z]", pw):
        issues.append("Password needs a lowercase letter.")
    if not re.search(r"[A-Z]", pw):
        issues.append("Password needs an uppercase letter.")
    if not re.search(r"[0-9]", pw):
        issues.append("Password needs a digit.")
    return issues


def escape_like(text):
    """Escape SQL LIKE wildcards so a search for '%' finds a real percent sign."""
    return re.sub(r"([\\%_])", r"\\\1", str(text))


def _length(errors, value, label, low, high):
    if not (low <= len(value) <= high):
        errors.append(f"{label} must be {low} to {high} characters.")


def _name_email(form, errors):
    name = clean(form.get("full_name"))
    email = clean_email(form.get("email"))
    _length(errors, name, "Full name", 2, 80)
    if not EMAIL_RE.match(email) or len(email) > 255:
        errors.append("Enter a valid email address.")
    return name, email


def validate_register(form):
    errors = []
    name, email = _name_email(form, errors)
    password = form.get("password") or ""
    errors.extend(password_issues(password))
    if password != (form.get("confirm_password") or ""):
        errors.append("Passwords do not match.")
    return {"full_name": name, "email": email, "password": password}, errors


def validate_login(form):
    errors = []
    email = clean_email(form.get("email"))
    password = form.get("password") or ""
    if not EMAIL_RE.match(email) or len(email) > 255:
        errors.append("Enter a valid email address.")
    if not password or len(password) > 200:
        errors.append("Enter your password.")
    return {"email": email, "password": password}, errors


def validate_profile(form):
    errors = []
    name, email = _name_email(form, errors)
    return {"full_name": name, "email": email}, errors


def validate_password_change(form):
    errors = []
    current = form.get("current_password") or ""
    new = form.get("new_password") or ""
    if not current:
        errors.append("Enter your current password.")
    errors.extend(password_issues(new))
    if new != (form.get("confirm_password") or ""):
        errors.append("New passwords do not match.")
    return {"current_password": current, "new_password": new}, errors


def validate_course(form):
    errors = []
    data = {
        "title": clean(form.get("title")),
        "category": clean(form.get("category")),
        "description": clean(form.get("description")),
    }
    _length(errors, data["title"], "Title", 3, 120)
    _length(errors, data["category"], "Category", 2, 50)
    _length(errors, data["description"], "Description", 10, 2000)
    return data, errors


def validate_lesson(form):
    errors = []
    data = {"title": clean(form.get("title")), "content": clean(form.get("content"))}
    _length(errors, data["title"], "Lesson title", 3, 120)
    _length(errors, data["content"], "Lesson content", 1, 10000)
    pos = clean(form.get("position"))
    if pos.isdigit() and 1 <= int(pos) <= 1000:
        data["position"] = int(pos)
    else:
        data["position"] = 1
        errors.append("Position must be a number from 1 to 1000.")
    return data, errors
