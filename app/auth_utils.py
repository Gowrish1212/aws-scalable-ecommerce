import datetime
from functools import wraps
import jwt
from flask import request, jsonify
from app.config import Config

def generate_token(user_id: int, email: str, role: str) -> str:
    payload = {
        "sub": str(user_id),
        "email": email,
        "role": role,
        "exp": datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=12)
    }
    return jwt.encode(payload, Config.SECRET_KEY, algorithm="HS256")

def token_required(admin_only: bool = False):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            auth_header = request.headers.get("Authorization", "")
            if not auth_header.startswith("Bearer "):
                return jsonify({"error": "Missing or invalid Authorization header"}), 401

            token = auth_header.split(" ", 1)[1]
            try:
                decoded = jwt.decode(token, Config.SECRET_KEY, algorithms=["HS256"])
            except jwt.ExpiredSignatureError:
                return jsonify({"error": "Token expired"}), 401
            except jwt.InvalidTokenError:
                return jsonify({"error": "Invalid token"}), 401

            if admin_only and decoded.get("role") != "admin":
                return jsonify({"error": "Admin privileges required"}), 403

            request.current_user = decoded
            return f(*args, **kwargs)
        return wrapper
    return decorator