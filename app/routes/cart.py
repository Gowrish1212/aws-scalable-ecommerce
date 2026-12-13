from flask import Blueprint, request, jsonify
from app.db import get_db_connection
from app.auth_utils import token_required

cart_bp = Blueprint("cart", __name__)

@cart_bp.route("", methods=["GET"])
@token_required()
def view_cart():
    user_id = int(request.current_user["sub"])
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT c.id AS cart_item_id, c.quantity,
                       p.id AS product_id, p.name, CAST(p.price AS DOUBLE) AS price,
                       p.stock, p.image_url,
                       ROUND(c.quantity * p.price, 2) AS subtotal
                FROM cart_items c
                JOIN products p ON c.product_id = p.id
                WHERE c.user_id = %s
                ORDER BY c.added_at DESC
                """,
                (user_id,),
            )
            items = cursor.fetchall()
        total = round(sum(float(item["subtotal"]) for item in items), 2)
        return jsonify({"items": items, "total": total}), 200
    finally:
        conn.close()

@cart_bp.route("", methods=["POST"])
@token_required()
def add_to_cart():
    user_id = int(request.current_user["sub"])
    data = request.get_json(silent=True) or {}
    product_id = data.get("product_id")
    quantity = int(data.get("quantity", 1))

    if not product_id or quantity < 1:
        return jsonify({"error": "Valid product_id and quantity >= 1 required"}), 400

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT stock FROM products WHERE id = %s", (product_id,))
            product = cursor.fetchone()
            if not product:
                return jsonify({"error": "Product not found"}), 404
            if product["stock"] < quantity:
                return jsonify({"error": "Insufficient stock"}), 400

            cursor.execute(
                """
                INSERT INTO cart_items (user_id, product_id, quantity)
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE quantity = LEAST(quantity + VALUES(quantity), %s)
                """,
                (user_id, product_id, quantity, product["stock"]),
            )
        conn.commit()
        return jsonify({"message": "Added to cart"}), 200
    finally:
        conn.close()

@cart_bp.route("/<int:product_id>", methods=["DELETE"])
@token_required()
def remove_from_cart(product_id: int):
    user_id = int(request.current_user["sub"])
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "DELETE FROM cart_items WHERE user_id = %s AND product_id = %s",
                (user_id, product_id),
            )
        conn.commit()
        return jsonify({"message": "Item removed"}), 200
    finally:
        conn.close()