# LearnSecure: E-Learning Management System (Python / Flask / MySQL)

A secure e-learning website. Students register, search courses, enroll, read lessons and track progress. Admins manage courses, lessons and users and review a security audit log. The look is inspired by Coursera.

**Stack:** HTML, CSS, JavaScript (frontend) | Python 3 + Flask (backend) | MySQL (database) | bcrypt, Flask-WTF, Flask-Limiter (security)

## Project layout

```
app.py              App setup: security headers, cookies, CSRF, errors, logging
security.py         Password hashing, login check, role check, access check, audit log
validators.py       Input validation for every form
db.py               MySQL access with parameterized queries (SQL injection defence)
extensions.py       CSRF protection and rate limiter
routes/             auth, main, courses, profile, admin
templates/          HTML pages (Jinja2: output is escaped automatically)
static/css, js      style.css and app.js (CSP blocks inline scripts)
schema.sql          Database tables
seed.py             Creates the first admin and sample courses
tests/              test_unit.py and test_integration.py
docs/               TESTING.md, DEPLOYMENT.md, PROJECT_REVIEW.md, VIVA_GUIDE.md
```

## Run it on Windows (VS Code)

You need **Python 3.10+** (python.org, tick "Add python.exe to PATH") and **MySQL** (XAMPP: start MySQL).

1. Open this folder in VS Code and open a terminal (Ctrl+`).
2. Create and activate a virtual environment, then install the packages:
   ```
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```
   If activation is blocked, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.
3. Database: if you already imported `schema.sql` for the earlier version, the `lms` database is ready. Otherwise run `mysql -u root < schema.sql` in the XAMPP shell.
4. Copy `.env.example` to `.env` (`copy .env.example .env`) and set:
   `DB_USER=root`, `DB_PASSWORD=` (empty), `DB_NAME=lms`, a `SECRET_KEY`, and `ADMIN_EMAIL` / `ADMIN_PASSWORD`.
   Generate the key with: `python -c "import secrets; print(secrets.token_hex(32))"`
5. Create the admin and sample courses: `python seed.py`
   (If the admin already exists from the earlier version it says so and keeps the same login.)
6. Start the site: `python app.py`, then open http://localhost:5000

## Run the tests

- Unit tests (no database needed): `python -m unittest tests.test_unit -v`
- Integration and security tests: in one terminal start the site with a higher rate limit
  (`$env:RATE_LIMIT="1000 per 15 minutes"; python app.py`), then in a second terminal run
  `python -m unittest tests.test_integration -v`

Full manual test plan: `docs/TESTING.md`. Defence preparation: `docs/VIVA_GUIDE.md`.

## Pages

| Page | URL | Who |
|---|---|---|
| Home, Explore courses, course page | `/`, `/courses/`, `/courses/<id>` | everyone |
| Register / Log in | `/register`, `/login` | visitors |
| Security explanation | `/security` | everyone |
| My learning (dashboard) | `/dashboard` | logged in |
| Lesson | `/courses/<id>/lessons/<id>` | enrolled students and admins |
| Profile and change password | `/profile/` | logged in |
| Admin panel, course editor | `/admin/` | admin only |
