import os
import sqlite3
from functools import wraps

import jwt
from dotenv import load_dotenv
from flask import Flask, current_app, g, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

from app.db import init_db
from app.extensions import db, migrate

load_dotenv()

JWT_SECRET = os.getenv("JWT_SECRET")
if not JWT_SECRET:
    raise RuntimeError("JWT_SECRET environment variable is required")


class Config:
    DEBUG = False
    DATABASE = os.getenv("DATABASE", "instance/recipes.db")
    SQLALCHEMY_DATABASE_URI = "sqlite:///recipes.db"
    JWT_SECRET = JWT_SECRET


class DevelopmentConfig(Config):
    DEBUG = True


class TestingConfig(Config):
    DEBUG = False
    DATABASE = "instance/recipes_test.db"
    SQLALCHEMY_DATABASE_URI = "sqlite:///recipes_test.db"


class ProductionConfig(Config):
    DEBUG = False


config_classes = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def hash_password(plaintext_password):
    return generate_password_hash(plaintext_password)


def verify_password(stored_hash, candidate_password):
    return check_password_hash(stored_hash, candidate_password)


def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "Missing or invalid token"}), 401

        token = auth_header.split(" ", 1)[1]
        try:
            payload = jwt.decode(
                token,
                current_app.config["JWT_SECRET"],
                algorithms=["HS256"],
            )
        except jwt.exceptions.ExpiredSignatureError:
            return jsonify({"error": "Token expired, please log in again"}), 401
        except jwt.exceptions.InvalidTokenError:
            return jsonify({"error": "Invalid token"}), 401

        g.user_id = payload.get("sub")
        g.role = payload.get("role")
        return f(*args, **kwargs)

    return decorated


def ensure_owner_or_admin(owner_id):
    if str(owner_id) != str(g.user_id) and g.role != "admin":
        return jsonify({"error": "forbidden: you do not own this recipe"}), 403
    return None


def get_db():
    if "db" not in g:
        db_path = current_app.config.get("DATABASE")
        g.db = sqlite3.connect(db_path)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def recipe_to_dict(row):
    return {
        "id": row.id,
        "title": row.title,
        "ingredients": row.ingredients,
        "instructions": row.instructions,
        "is_public": bool(row.is_public),
    }


def create_app(config_name="development"):
    app = Flask(__name__)
    config_class = config_classes.get(config_name, Config)
    app.config.from_object(config_class)

    db.init_app(app)
    migrate.init_app(app, db)
    init_db(app)

    @app.teardown_appcontext
    def close_db(exception):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    @app.get("/")
    def hello():
        return jsonify({"message": "Recipe Box API", "recipes": "/recipes"})

    # Import inside the factory to avoid circular imports with shared helpers.
    from app.routes.auth import auth_bp
    from app.routes.recipes import recipes_bp

    app.register_blueprint(auth_bp, url_prefix="")
    app.register_blueprint(recipes_bp, url_prefix="/recipes")
    return app
