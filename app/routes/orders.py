from flask import Blueprint, request, jsonify
from app.db import get_db_connection
from app.auth_utils import token_required

orders_bp = Blueprint("orders", __name__)

@orders_bp.route("/checkout", methods=["POST"])
@token_required()
def checkout():
    user_id = int(request.current_user["sub"])
    data = request.get_json(silent=True) or {}
    shipping_address = (data.get("shipping_address") or "").strip()

    if not shipping_address:
        return jsonify({"error": "Shipping address is required"}), 400

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT c.product_id, c.quantity, p.name, p.price, p.stock
                FROM cart_items c
                JOIN products p ON c.product_id = p.id
                WHERE c.user_id = %s
                FOR UPDATE
                """,
                (user_id,),
            )
            cart_rows = cursor.fetchall()

            if not cart_rows:
                conn.rollback()
                return jsonify({"error": "Your cart is empty"}), 400

            total_amount = 0
            for row in cart_rows:
                if row["stock"] < row["quantity"]:
                    conn.rollback()
                    return jsonify({"error": f"Insufficient stock for {row['name']}"}), 409
                total_amount += float(row["price"]) * row["quantity"]

            cursor.execute(
                "INSERT INTO orders (user_id, total_amount, shipping_address, status) VALUES (%s, %s, %s, 'PLACED')",
                (user_id, round(total_amount, 2), shipping_address),
            )
            order_id = cursor.lastrowid

            for row in cart_rows:
                cursor.execute(
                    "INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (%s, %s, %s, %s)",
                    (order_id, row["product_id"], row["quantity"], row["price"]),
                )
                cursor.execute(
                    "UPDATE products SET stock = stock - %s WHERE id = %s",
                    (row["quantity"], row["product_id"]),
                )

            cursor.execute("DELETE FROM cart_items WHERE user_id = %s", (user_id,))

        conn.commit()
        return jsonify({
            "message": "Order placed successfully",
            "order_id": order_id,
            "total_amount": round(total_amount, 2),
            "status": "PLACED",
        }), 201
    except Exception as exc:
        conn.rollback()
        return jsonify({"error": f"Checkout failed: {exc}"}), 500
    finally:
        conn.close()

@orders_bp.route("", methods=["GET"])
@token_required()
def order_history():
    user_id = int(request.current_user["sub"])
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, CAST(total_amount AS DOUBLE) AS total_amount,
                       shipping_address, status, created_at
                FROM orders
                WHERE user_id = %s
                ORDER BY created_at DESC
                """,
                (user_id,),
            )
            orders = cursor.fetchall()

            for order in orders:
                cursor.execute(
                    """
                    SELECT oi.quantity, CAST(oi.unit_price AS DOUBLE) AS unit_price,
                           p.name AS product_name, p.image_url
                    FROM order_items oi
                    JOIN products p ON oi.product_id = p.id
                    WHERE oi.order_id = %s
                    """,
                    (order["id"],),
                )
                order["items"] = cursor.fetchall()

        return jsonify({"orders": orders}), 200
    finally:
        conn.close()