"""Users and recipes.

The ORM classes match the existing tables. Recipe reads, creation, and updates
use the ORM; recipe deletion and user queries still use sqlite3 helpers.
"""

import sqlite3

from sqlalchemy.exc import IntegrityError

from .db import get_db
from .extensions import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.Text, nullable=False, unique=True)
    password_hash = db.Column(db.Text, nullable=False)
    role = db.Column(db.Text, nullable=False, default="user")
    recipes = db.relationship("Recipe", back_populates="user", lazy=True)

    def __repr__(self):
        return f"<User {self.id} {self.username}>"


class Recipe(db.Model):
    __tablename__ = "recipes"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.Text, nullable=False, unique=True)
    ingredients = db.Column(db.Text, nullable=False)
    instructions = db.Column(db.Text, nullable=False, default="")
    is_public = db.Column(db.Integer, nullable=False, default=1)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    user = db.relationship("User", back_populates="recipes")

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "ingredients": self.ingredients,
            "instructions": self.instructions,
            "is_public": bool(self.is_public),
            "user_id": self.user_id,
        }

    def __repr__(self):
        return f"<Recipe {self.id} {self.title}>"


# --- mixed ORM and hand-written sqlite3 helpers --------------------------------


class DuplicateError(Exception):
    """A UNIQUE column (username, recipe title) already holds this value."""


def recipe_to_dict(row):
    return {
        "id": row["id"],
        "title": row["title"],
        "ingredients": row["ingredients"],
        "instructions": row["instructions"],
        "is_public": bool(row["is_public"]),
        "user_id": row["user_id"],
    }


def user_to_dict(row):
    # Never include password_hash in a response.
    return {"id": row["id"], "username": row["username"], "role": row["role"]}


# --- recipes --------------------------------------------------------------------


def find_recipe(recipe_id):
    # Used by the remaining raw-SQL recipe write path (delete).
    return get_db().execute(
        "SELECT * FROM recipes WHERE id = ?", (recipe_id,)
    ).fetchone()


def insert_recipe(title, ingredients, instructions, is_public, user_id):
    recipe = Recipe(
        title=title,
        ingredients=ingredients,
        instructions=instructions,
        is_public=is_public,
        user_id=user_id,
    )
    db.session.add(recipe)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise DuplicateError()
    return recipe.id


def update_recipe(recipe_id, changes):
    recipe = Recipe.query.get(recipe_id)
    if recipe is None:
        return

    for column, value in changes.items():
        setattr(recipe, column, value)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise DuplicateError()


def delete_recipe(recipe_id):
    db = get_db()
    db.execute("DELETE FROM recipes WHERE id = ?", (recipe_id,))
    db.commit()


# --- users ----------------------------------------------------------------------


def all_users():
    return get_db().execute("SELECT * FROM users ORDER BY id").fetchall()


def find_user(user_id):
    return get_db().execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


def find_user_by_username(username):
    return get_db().execute(
        "SELECT * FROM users WHERE username = ?", (username,)
    ).fetchone()


def insert_user(username, password_hash):
    db = get_db()
    try:
        cur = db.execute(
            "INSERT INTO users (username, password_hash, role) VALUES (?, ?, 'user')",
            (username, password_hash),
        )
        db.commit()
    except sqlite3.IntegrityError:
        raise DuplicateError()
    return cur.lastrowid
