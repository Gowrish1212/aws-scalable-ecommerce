from flask import Blueprint, request, jsonify
from app.db import get_db_connection
from app.auth_utils import token_required
from app.s3_utils import create_presigned_upload

admin_bp = Blueprint("admin", __name__)

@admin_bp.route("/presign-upload", methods=["POST"])
@token_required(admin_only=True)
def presign_upload():
    data = request.get_json(silent=True) or {}
    content_type = data.get("content_type", "image/jpeg")
    try:
        result = create_presigned_upload(content_type)
        return jsonify(result), 200
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 502

@admin_bp.route("/products", methods=["POST"])
@token_required(admin_only=True)
def create_product():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    description = (data.get("description") or "").strip()
    category = (data.get("category") or "General").strip()
    price = data.get("price")
    stock = int(data.get("stock", 0))
    image_url = (data.get("image_url") or "").strip()

    if not name or price is None or float(price) < 0:
        return jsonify({"error": "Product name and valid price are required"}), 400

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO products (name, description, category, price, stock, image_url)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (name, description, category, float(price), stock, image_url),
            )
            product_id = cursor.lastrowid
        conn.commit()
        return jsonify({"message": "Product created", "product_id": product_id}), 201
    finally:
        conn.close()

@admin_bp.route("/products/<int:product_id>", methods=["PUT"])
@token_required(admin_only=True)
def update_product(product_id: int):
    data = request.get_json(silent=True) or {}
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                UPDATE products
                SET name = COALESCE(%s, name),
                    description = COALESCE(%s, description),
                    category = COALESCE(%s, category),
                    price = COALESCE(%s, price),
                    stock = COALESCE(%s, stock),
                    image_url = COALESCE(%s, image_url)
                WHERE id = %s
                """,
                (
                    data.get("name"),
                    data.get("description"),
                    data.get("category"),
                    data.get("price"),
                    data.get("stock"),
                    data.get("image_url"),
                    product_id,
                ),
            )
        conn.commit()
        return jsonify({"message": "Product updated"}), 200
    finally:
        conn.close()

@admin_bp.route("/products/<int:product_id>", methods=["DELETE"])
@token_required(admin_only=True)
def delete_product(product_id: int):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM products WHERE id = %s", (product_id,))
        conn.commit()
        return jsonify({"message": "Product deleted"}), 200
    finally:
        conn.close()

@admin_bp.route("/orders/<int:order_id>/status", methods=["PATCH"])
@token_required(admin_only=True)
def update_order_status(order_id: int):
    data = request.get_json(silent=True) or {}
    status = (data.get("status") or "").upper()
    valid_statuses = {"PLACED", "PROCESSING", "SHIPPED", "DELIVERED", "CANCELLED"}
    if status not in valid_statuses:
        return jsonify({"error": f"Status must be one of {sorted(valid_statuses)}"}), 400

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("UPDATE orders SET status = %s WHERE id = %s", (status, order_id))
        conn.commit()
        return jsonify({"message": f"Order #{order_id} updated to {status}"}), 200
    finally:
        conn.close()