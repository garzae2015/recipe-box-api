import sqlite3


SCHEMA = """
CREATE TABLE IF NOT EXISTS recipes (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL UNIQUE,
    ingredients TEXT NOT NULL,
    instructions TEXT NOT NULL DEFAULT '',
    is_public INTEGER NOT NULL DEFAULT 1,
    owner_id INTEGER
);

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'user'
);
"""


def get_db_connection(app):
    return sqlite3.connect(app.config["DATABASE"])


def fetch_all_recipes(db):
    return db.execute(
        "SELECT * FROM recipes ORDER BY id"
    ).fetchall()


def init_db(app):
    connection = get_db_connection(app)
    try:
        connection.executescript(SCHEMA)
        connection.commit()
    finally:
        connection.close()