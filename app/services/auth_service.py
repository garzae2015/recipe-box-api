import sqlite3

from werkzeug.security import generate_password_hash

from app import verify_password


class UserConflict(Exception):
    """Raised when a user violates a database uniqueness constraint."""


def register_user(db, username, email, raw_password):
    password_hash = generate_password_hash(raw_password)
    try:
        cur = db.execute(
            "INSERT INTO users (username, email, password_hash) "
            "VALUES (?, ?, ?)",
            (username, email, password_hash),
        )
        db.commit()
    except sqlite3.IntegrityError as exc:
        raise UserConflict from exc

    return db.execute(
        "SELECT id, username, email FROM users WHERE id = ?",
        (cur.lastrowid,),
    ).fetchone()


def find_user_for_login(db, username):
    return db.execute(
        "SELECT id, username, password_hash, role FROM users "
        "WHERE username = ?",
        (username,),
    ).fetchone()


def authenticate_user(db, username, password):
    user = find_user_for_login(db, username)
    if user is None:
        return None

    if not verify_password(user["password_hash"], password):
        return None

    return user