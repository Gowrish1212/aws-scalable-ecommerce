from flask import Blueprint, request, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
import pymysql
from app.db import get_db_connection
from app.auth_utils import generate_token, token_required

auth_bp = Blueprint("auth", __name__)

@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    full_name = (data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not full_name or not email or len(password) < 6:
        return jsonify({"error": "Name, valid email, and password (min 6 chars) are required"}), 400

    password_hash = generate_password_hash(password)
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO users (full_name, email, password_hash, role) VALUES (%s, %s, %s, 'customer')",
                (full_name, email, password_hash),
            )
            user_id = cursor.lastrowid
        conn.commit()
        token = generate_token(user_id, email, "customer")
        return jsonify({
            "message": "Registration successful",
            "token": token,
            "user": {"id": user_id, "full_name": full_name, "email": email, "role": "customer"},
        }), 201
    except pymysql.err.IntegrityError:
        conn.rollback()
        return jsonify({"error": "Email is already registered"}), 409
    finally:
        conn.close()

@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT id, full_name, email, password_hash, role FROM users WHERE email = %s",
                (email,),
            )
            user = cursor.fetchone()

        if not user or not check_password_hash(user["password_hash"], password):
            return jsonify({"error": "Invalid email or password"}), 401

        token = generate_token(user["id"], user["email"], user["role"])
        return jsonify({
            "token": token,
            "user": {
                "id": user["id"],
                "full_name": user["full_name"],
                "email": user["email"],
                "role": user["role"],
            },
        }), 200
    finally:
        conn.close()

@auth_bp.route("/me", methods=["GET"])
@token_required()
def get_profile():
    user_id = int(request.current_user["sub"])
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT id, full_name, email, role, created_at FROM users WHERE id = %s",
                (user_id,),
            )
            user = cursor.fetchone()
        if not user:
            return jsonify({"error": "User not found"}), 404
        return jsonify({"user": user}), 200
    finally:
        conn.close()