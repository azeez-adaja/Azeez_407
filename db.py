"""Database access (MySQL through PyMySQL).

SQL INJECTION DEFENCE: every query is written with %s placeholders and the values are
passed separately:   query("SELECT ... WHERE email = %s", (email,))
The driver escapes the values, so user input can never change the meaning of the SQL.
We NEVER build SQL by joining user input into the text.
"""
import os

import pymysql
from flask import g
from pymysql.cursors import DictCursor


def connect():
    return pymysql.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME"),
        charset="utf8mb4",
        cursorclass=DictCursor,
        autocommit=True,
    )


def get_db():
    """One connection per request, stored on Flask's `g` and closed afterwards."""
    if "db" not in g:
        g.db = connect()
    return g.db


def close_db(_exc=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def query(sql, params=(), one=False):
    """Run a SELECT. Returns a list of dict rows, or a single row/None when one=True."""
    with get_db().cursor() as cur:
        cur.execute(sql, params)
        rows = cur.fetchall()
    if one:
        return rows[0] if rows else None
    return rows


def execute(sql, params=()):
    """Run INSERT/UPDATE/DELETE. Returns the new row id (for INSERT)."""
    with get_db().cursor() as cur:
        cur.execute(sql, params)
        return cur.lastrowid
