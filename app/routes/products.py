from flask import Blueprint, request, jsonify
from app.db import get_db_connection

products_bp = Blueprint("products", __name__)

@products_bp.route("", methods=["GET"])
def list_products():
    search = (request.args.get("q") or "").strip()
    category = (request.args.get("category") or "").strip()

    query = "SELECT id, name, description, category, CAST(price AS DOUBLE) AS price, stock, image_url FROM products WHERE 1=1"
    params = []

    if search:
        query += " AND (name LIKE %s OR description LIKE %s)"
        like_term = f"%{search}%"
        params.extend([like_term, like_term])

    if category:
        query += " AND category = %s"
        params.append(category)

    query += " ORDER BY created_at DESC"

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(query, params)
            items = cursor.fetchall()
        return jsonify({"products": items}), 200
    finally:
        conn.close()

@products_bp.route("/<int:product_id>", methods=["GET"])
def get_product(product_id: int):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT id, name, description, category, CAST(price AS DOUBLE) AS price, stock, image_url FROM products WHERE id = %s",
                (product_id,),
            )
            product = cursor.fetchone()
        if not product:
            return jsonify({"error": "Product not found"}), 404
        return jsonify({"product": product}), 200
    finally:
        conn.close()