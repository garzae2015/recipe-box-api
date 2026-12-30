from datetime import datetime, timedelta, timezone

import jwt
from flask import Blueprint, current_app, jsonify, request

from app import get_db
from app.services.auth_service import (
    UserConflict,
    authenticate_user,
    register_user,
)

auth_bp = Blueprint("auth", __name__)


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True)
    if (
        not data
        or not data.get("username")
        or not data.get("email")
        or not data.get("password")
    ):
        return jsonify(
            {"error": "username, email, and password are required"}
        ), 400

    db = get_db()
    try:
        user = register_user(
            db,
            data["username"],
            data["email"],
            data["password"],
        )
    except UserConflict:
        return jsonify({"error": "username or email already exists"}), 409

    return (
        jsonify({
            "id": user["id"],
            "username": user["username"],
            "email": user["email"],
        }),
        201,
    )


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    username = data.get("username")
    password = data.get("password")
    if not username or not password:
        return jsonify({"error": "Invalid credentials"}), 401

    db = get_db()
    user = authenticate_user(db, username, password)
    if user is None:
        return jsonify({"error": "Invalid credentials"}), 401

    payload = {
        "sub": str(user["id"]),
        "role": user["role"],
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
    }
    token = jwt.encode(
        payload,
        current_app.config["JWT_SECRET"],
        algorithm="HS256",
    )
    return jsonify({"token": token}), 200