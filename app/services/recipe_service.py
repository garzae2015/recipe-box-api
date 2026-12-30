import sqlite3


class RecipeConflict(Exception):
    """Raised when a recipe violates a database uniqueness constraint."""


def get_recipe_by_id(db, recipe_id):
    return db.execute(
        "SELECT * FROM recipes WHERE id = ?", (recipe_id,)
    ).fetchone()


def get_recipe_owner_by_id(db, recipe_id):
    return db.execute(
        "SELECT owner_id FROM recipes WHERE id = ?", (recipe_id,)
    ).fetchone()


def get_recipes_for_user(db, user_id):
    return db.execute(
        "SELECT * FROM recipes WHERE owner_id = ? ORDER BY id",
        (user_id,),
    ).fetchall()


def create_recipe_for_user(db, user_id, recipe_data):
    try:
        cur = db.execute(
            "INSERT INTO recipes "
            "(title, ingredients, instructions, is_public, owner_id) "
            "VALUES (?, ?, ?, ?, ?)",
            (
                recipe_data["title"],
                recipe_data["ingredients"],
                recipe_data["instructions"],
                1 if recipe_data["is_public"] else 0,
                user_id,
            ),
        )
        db.commit()
    except sqlite3.IntegrityError as exc:
        raise RecipeConflict from exc

    return db.execute(
        "SELECT * FROM recipes WHERE id = ?", (cur.lastrowid,)
    ).fetchone()


def update_recipe_fields(db, recipe_id, fields_sql, values):
    try:
        db.execute(
            f"UPDATE recipes SET {fields_sql} WHERE id = ?",
            [*values, recipe_id],
        )
        db.commit()
    except sqlite3.IntegrityError as exc:
        raise RecipeConflict from exc

    return db.execute(
        "SELECT * FROM recipes WHERE id = ?", (recipe_id,)
    ).fetchone()


def delete_recipe_by_id(db, recipe_id):
    db.execute("DELETE FROM recipes WHERE id = ?", (recipe_id,))
    db.commit()