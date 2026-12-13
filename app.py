"""Recipe Box API — BE104 course skeleton.

A working Flask + SQLite CRUD API for recipes. It stores data perfectly —
and it trusts everyone. There is no authentication and no authorization yet.
That is the point: you will add both, lesson by lesson, in Units 2 and 3.
"""

import sqlite3

from flask import Flask, g, jsonify, request
from werkzeug.security import generate_password_hash, check_password_hash
import os 
from dotenv import load_dotenv
import jwt
from datetime import datetime, timedelta

DATABASE = "recipes.db"
load_dotenv()
JWT_SECRET = os.getenv("JWT_SECRET")

def hash_password(plaintext_password):
    return generate_password_hash(plaintext_password)

def verify_password(stored_hash, candidate_password):
    return check_password_hash(stored_hash, candidate_password)

app = Flask(__name__)

@app.get("/debug-jwt-secret")
def debug_jwt_secret():
    if JWT_SECRET:
        return jsonify({"has_secret": True})
    else:
        return jsonify({"has_secret": False}), 500


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(exception):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def recipe_to_dict(row):
    return {
        "id": row["id"],
        "title": row["title"],
        "ingredients": row["ingredients"],
        "instructions": row["instructions"],
        "is_public": bool(row["is_public"]),
    }


@app.get("/")
def hello():
    return jsonify({"message": "Recipe Box API", "recipes": "/recipes"})


@app.get("/recipes")
def list_recipes():
    rows = get_db().execute("SELECT * FROM recipes ORDER BY id").fetchall()
    return jsonify([recipe_to_dict(r) for r in rows])


@app.get("/recipes/<int:recipe_id>")
def get_recipe(recipe_id):
    row = get_db().execute(
        "SELECT * FROM recipes WHERE id = ?", (recipe_id,)
    ).fetchone()
    if row is None:
        return jsonify({"error": "recipe not found"}), 404
    return jsonify(recipe_to_dict(row))

@app.post("/recipes")
def create_recipe():
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return jsonify({"error": "Missing or invalid token"}), 401

    token = auth_header.split(" ", 1)[1]
    
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except jwt.exceptions.InvalidTokenError:
        return jsonify({"error": "Invalid token"}), 401
    
    user_id = payload.get("sub")
    print("create_recipe user_id from token:", user_id)
    
    data = request.get_json(silent=True)
    if not data or not data.get("title") or not data.get("ingredients"):
        return jsonify({"error": "title and ingredients are required"}), 400
    db = get_db()
    try:
        cur = db.execute(
            "INSERT INTO recipes (title, ingredients, instructions, is_public, owner_id)"
            " VALUES (?, ?, ?, ?, ?)",
            (
                data["title"],
                data["ingredients"],
                data.get("instructions", ""),
                1 if data.get("is_public", True) else 0,
                user_id,
            ),
        )
        db.commit()
    except sqlite3.IntegrityError:
        return jsonify({"error": "a recipe with that title already exists"}), 409
    row = db.execute(
        "SELECT * FROM recipes WHERE id = ?", (cur.lastrowid,)
    ).fetchone()
    return jsonify(recipe_to_dict(row)), 201


@app.patch("/recipes/<int:recipe_id>")
def update_recipe(recipe_id):
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return jsonify({"error": "Missing or invalid token"}), 401

    token = auth_header.split(" ", 1)[1]

    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        print("decoded payload in update_recipe:", payload)
    except jwt.exceptions.InvalidTokenError:
        return jsonify({"error": "Invalid token"}), 401

    user_id = payload.get("sub")
    print("update_recipe user_id from token:", user_id)
    
    role = payload.get("role")
    print("update_recipe role from token:", role)

    data = request.get_json(silent=True)

    if not data:
        return jsonify({"error": "a JSON body is required"}), 400
    fields, values = [], []
    for column in ("title", "ingredients", "instructions"):
        if column in data:
            fields.append(f"{column} = ?")
            values.append(data[column])
    if "is_public" in data:
        fields.append("is_public = ?")
        values.append(1 if data["is_public"] else 0)
    if not fields:
        return jsonify({"error": "nothing to update"}), 400
    values.append(recipe_id)
    db = get_db()
    
    existing = db.execute(
        "SELECT owner_id FROM recipes WHERE id = ?", (recipe_id,)
    ).fetchone()
    if existing is None:
        return jsonify({"error": "recipe not found"}), 404
    
    owner_id = str(existing["owner_id"])
    
    if owner_id != str(user_id) and role != "admin":
        return jsonify({"error": "forbidden: you do not own this recipe"}), 403
    
    try:
        cur = db.execute(
            f"UPDATE recipes SET {', '.join(fields)} WHERE id = ?", values
        )
        db.commit()
    except sqlite3.IntegrityError:
        return jsonify({"error": "a recipe with that title already exists"}), 409
    
    row = db.execute(
        "SELECT * FROM recipes WHERE id = ?", (recipe_id,)
    ).fetchone()
    return jsonify(recipe_to_dict(row))

@app.post("/register")
def register():
    data = request.get_json(silent=True)
    if (
        not data
        or not data.get("username")
        or not data.get("email")
        or not data.get("password")
    ):
        return jsonify({"error": "username, email, and password are required"}), 400

    db = get_db()
    password_hash = hash_password(data["password"])

    try:
        cur = db.execute(
            "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
            (data["username"], data["email"], password_hash),
        )
        db.commit()
    except sqlite3.IntegrityError:
        return jsonify({"error": "username or email already exists"}), 409

    user = db.execute(
        "SELECT id, username, email FROM users WHERE id = ?", (cur.lastrowid,)
    ).fetchone()

    return (
        jsonify(
            {
                "id": user["id"],
                "username": user["username"],
                "email": user["email"],
            }
        ),
        201,
    )


@app.delete("/recipes/<int:recipe_id>")
def delete_recipe(recipe_id):
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return jsonify({"error": "Missing or invalid token"}), 401

    token = auth_header.split(" ", 1)[1]

    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except jwt.exceptions.ExpiredSignatureError:
        return jsonify({"error": "Token expired, please log in again"}), 401
    except jwt.exceptions.InvalidTokenError:
        return jsonify({"error": "Invalid token"}), 401

    user_id = payload.get("sub")
    role = payload.get("role")
    print("delete_recipe user_id from token:", user_id)
    print("delete_recipe role from token:", role)

    db = get_db()

    existing = db.execute(
        "SELECT owner_id FROM recipes WHERE id = ?", (recipe_id,)
    ).fetchone()
    if existing is None:
        return jsonify({"error": "recipe not found"}), 404

    owner_id = str(existing["owner_id"])

    if owner_id != str(user_id) and role != "admin":
        return jsonify({"error": "forbidden: you do not own this recipe"}), 403

    cur = db.execute("DELETE FROM recipes WHERE id = ?", (recipe_id,))
    db.commit()
    return "", 204

@app.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    username = data.get("username")
    password = data.get("password")

    if not username or not password:
        return jsonify({"error": "Invalid credentials"}), 401

    db = get_db()
    user = db.execute(
        "SELECT id, username, password_hash, role FROM users WHERE username = ?",
        (username,),
    ).fetchone()

    if user is None:
        return jsonify({"error": "Invalid credentials"}), 401

    if not verify_password(user["password_hash"], password):
        return jsonify({"error": "Invalid credentials"}), 401

    payload = {
        "sub": str(user["id"]),
        "role": user["role"],  # now this exists
        "exp": datetime.utcnow() + timedelta(hours=1),
    }

    token = jwt.encode(payload, JWT_SECRET, algorithm="HS256")
    return jsonify({"token": token}), 200

if __name__ == "__main__":
    app.run(debug=True)
 