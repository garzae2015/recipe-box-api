from flask import Blueprint, g, jsonify, request

from app import ensure_owner_or_admin, get_db, recipe_to_dict, token_required
from app.db import fetch_all_recipes
from app.services.recipe_service import (
    RecipeConflict,
    create_recipe_for_user,
    delete_recipe_by_id,
    get_recipe_by_id,
    get_recipe_owner_by_id,
    get_recipes_for_user,
    update_recipe_fields,
)

recipes_bp = Blueprint("recipes", __name__)


def validate_recipe_data(data):
    if (
        not isinstance(data, dict)
        or not data.get("title")
        or not data.get("ingredients")
    ):
        return None

    return {
        "title": data["title"],
        "ingredients": data["ingredients"],
        "instructions": data.get("instructions", ""),
        "is_public": bool(data.get("is_public", True)),
    }


@recipes_bp.get("/")
def list_recipes():
    db = get_db()
    rows = fetch_all_recipes(db)
    return jsonify([recipe_to_dict(row) for row in rows])


@recipes_bp.get("/mine/")
@token_required
def list_my_recipes():
    db = get_db()
    rows = get_recipes_for_user(db, g.user_id)
    return jsonify([recipe_to_dict(row) for row in rows])


@recipes_bp.get("/<int:recipe_id>")
def get_recipe(recipe_id):
    db = get_db()
    row = get_recipe_by_id(db, recipe_id)
    if row is None:
        return jsonify({"error": "recipe not found"}), 404
    return jsonify(recipe_to_dict(row))


@recipes_bp.post("/")
@token_required
def create_recipe():
    data = request.get_json(silent=True)
    recipe_data = validate_recipe_data(data)
    if recipe_data is None:
        return jsonify({"error": "title and ingredients are required"}), 400

    db = get_db()
    try:
        row = create_recipe_for_user(db, g.user_id, recipe_data)
    except RecipeConflict:
        return jsonify(
            {"error": "a recipe with that title already exists"}
        ), 409

    return jsonify(recipe_to_dict(row)), 201


@recipes_bp.patch("/<int:recipe_id>")
@token_required
def update_recipe(recipe_id):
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

    db = get_db()
    existing = get_recipe_owner_by_id(db, recipe_id)
    if existing is None:
        return jsonify({"error": "recipe not found"}), 404

    forbidden = ensure_owner_or_admin(existing["owner_id"])
    if forbidden:
        return forbidden

    fields_sql = ", ".join(fields)
    try:
        row = update_recipe_fields(db, recipe_id, fields_sql, values)
    except RecipeConflict:
        return jsonify(
            {"error": "a recipe with that title already exists"}
        ), 409

    return jsonify(recipe_to_dict(row))


@recipes_bp.delete("/<int:recipe_id>")
@token_required
def delete_recipe(recipe_id):
    db = get_db()
    existing = get_recipe_owner_by_id(db, recipe_id)
    if existing is None:
        return jsonify({"error": "recipe not found"}), 404

    forbidden = ensure_owner_or_admin(existing["owner_id"])
    if forbidden:
        return forbidden

    delete_recipe_by_id(db, recipe_id)
    return "", 204