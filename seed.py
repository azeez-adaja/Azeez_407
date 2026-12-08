"""Creates the first admin account and sample courses.

Usage: put ADMIN_EMAIL / ADMIN_PASSWORD in .env, then run:  python seed.py
Safe to run twice: it skips anything that already exists.
"""
import os
import sys

from dotenv import load_dotenv

load_dotenv()

import db  # noqa: E402
from security import hash_password  # noqa: E402
from validators import clean, clean_email, password_issues  # noqa: E402

SAMPLES = [
    ("Introduction to Web Development", "Programming",
     "Learn how websites work: HTML, CSS and a first look at JavaScript.",
     [("How the web works", "Browsers send requests to servers, and servers send back HTML, CSS and JavaScript."),
      ("HTML basics", "HTML describes the structure of a page using elements such as headings, paragraphs and links."),
      ("Styling with CSS", "CSS controls colours, layout and spacing. Media queries make a page responsive.")]),
    ("Web Application Security Basics", "Security",
     "Understand the most common web attacks and how developers defend against them.",
     [("Why security matters", "Web apps handle personal data. One flaw can expose every user."),
      ("SQL injection", "Attackers insert SQL into inputs. Parameterized queries keep data separate from commands."),
      ("Cross-Site Scripting (XSS)", "Attackers inject scripts into pages. Output encoding and a Content Security Policy stop them.")]),
    ("Databases with MySQL", "Data",
     "Design tables, write queries and understand relationships between data.",
     [("Tables and keys", "A table stores rows. A primary key identifies each row; a foreign key links tables."),
      ("Writing SELECT queries", "SELECT reads data. WHERE filters rows and ORDER BY sorts them.")]),
    ("Python for Beginners", "Programming",
     "Start programming with Python: variables, decisions, loops and functions.",
     [("Variables and types", "A variable stores a value such as a number or text."),
      ("Loops and functions", "Loops repeat actions. Functions group steps so you can reuse them.")]),
]


def main():
    name = clean(os.getenv("ADMIN_NAME", "System Admin"))
    email = clean_email(os.getenv("ADMIN_EMAIL"))
    password = os.getenv("ADMIN_PASSWORD", "")
    issues = password_issues(password)
    if not email or issues:
        sys.exit("Set a valid ADMIN_EMAIL and a strong ADMIN_PASSWORD in .env first.\n" + "\n".join(issues))

    conn = db.connect()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM users WHERE email = %s", (email,))
            row = cur.fetchone()
            if row:
                admin_id = row["id"]
                print("Admin already exists, skipping.")
            else:
                cur.execute(
                    "INSERT INTO users (full_name, email, password_hash, role) VALUES (%s, %s, %s, 'admin')",
                    (name, email, hash_password(password)),
                )
                admin_id = cur.lastrowid
                print(f"Admin created: {email}")

            cur.execute("SELECT COUNT(*) AS n FROM courses")
            if cur.fetchone()["n"] == 0:
                for title, category, description, lessons in SAMPLES:
                    cur.execute(
                        "INSERT INTO courses (title, category, description, created_by) VALUES (%s, %s, %s, %s)",
                        (title, category, description, admin_id),
                    )
                    course_id = cur.lastrowid
                    for pos, (lt, lc) in enumerate(lessons, start=1):
                        cur.execute(
                            "INSERT INTO lessons (course_id, title, content, position) VALUES (%s, %s, %s, %s)",
                            (course_id, lt, lc, pos),
                        )
                print("Sample courses added.")
            else:
                print("Courses already exist, skipping samples.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
