import os
from functools import wraps

from dotenv import load_dotenv
from flask import Flask, render_template, request, jsonify, session
from werkzeug.security import generate_password_hash, check_password_hash
import pymysql
from pymysql.cursors import DictCursor

# Load environment variables from .env
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "mysecretkey")

# Database configuration
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "ecommerce_db")


def get_connection(with_db=True):
    return pymysql.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME if with_db else None,
        cursorclass=DictCursor,
        autocommit=False
    )


def initialize_database():

    conn = get_connection(with_db=False)

    try:
        with conn.cursor() as cur:
            cur.execute(
                f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
        conn.commit()
    finally:
        conn.close()

    conn = get_connection()

    try:
        with conn.cursor() as cur:

            cur.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(100) NOT NULL,
                    email VARCHAR(150) NOT NULL UNIQUE,
                    password_hash VARCHAR(255) NOT NULL,
                    role ENUM('admin','user') NOT NULL DEFAULT 'user',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS products (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(150) NOT NULL,
                    description TEXT,
                    price DECIMAL(10,2) NOT NULL,
                    image_url TEXT,
                    stock INT NOT NULL DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS orders (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    total DECIMAL(10,2) NOT NULL,
                    status ENUM(
                        'Placed','Processing','Shipped',
                        'Delivered','Cancelled'
                    ) NOT NULL DEFAULT 'Placed',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id)
                )
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS order_items (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    order_id INT NOT NULL,
                    product_id INT NOT NULL,
                    product_name VARCHAR(150) NOT NULL,
                    quantity INT NOT NULL,
                    price DECIMAL(10,2) NOT NULL,
                    FOREIGN KEY (order_id)
                    REFERENCES orders(id) ON DELETE CASCADE,
                    FOREIGN KEY (product_id) REFERENCES products(id)
                )
            """)

            cur.execute(
                "SELECT id FROM users WHERE email=%s",
                ("admin@example.com",)
            )

            if not cur.fetchone():
                cur.execute(
                    """INSERT INTO users
                    (name,email,password_hash,role)
                    VALUES (%s,%s,%s,'admin')""",
                    (
                        "Store Admin",
                        "admin@example.com",
                        generate_password_hash("Admin@123")
                    )
                )

            cur.execute("SELECT COUNT(*) AS n FROM products")

            if cur.fetchone()["n"] == 0:

                sample = [
                    ("Wireless Headphones",
                     "Comfortable over-ear headphones.",
                     1499,
                     "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=600",
                     20),

                    ("Smart Watch",
                     "Track your activity.",
                     2299,
                     "https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=600",
                     15),

                    ("Backpack",
                     "Lightweight backpack.",
                     999,
                     "https://images.unsplash.com/photo-1553062407-98eeb64c6a62?w=600",
                     25),

                    ("Running Shoes",
                     "Everyday running shoes.",
                     1899,
                     "https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=600",
                     12)
                ]

                cur.executemany(
                    """INSERT INTO products
                    (name,description,price,image_url,stock)
                    VALUES (%s,%s,%s,%s,%s)""",
                    sample
                )

        conn.commit()

    finally:
        conn.close()


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            return jsonify({"error": "Please log in first."}), 401
        return fn(*args, **kwargs)
    return wrapper


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            return jsonify({"error": "Please log in first."}), 401

        if session.get("role") != "admin":
            return jsonify({"error": "Admin access only."}), 403

        return fn(*args, **kwargs)
    return wrapper


def current_user():
    if not session.get("user_id"):
        return None

    return {
        k: session.get(k)
        for k in ("user_id", "name", "email", "role")
    }


@app.route("/")
def home():
    return render_template("index.html")


@app.get("/api/products")
def list_products():
    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM products ORDER BY id DESC")
            products = cur.fetchall()

        return jsonify(products)

    finally:
        conn.close()


@app.post("/api/auth/register")
def register():

    data = request.get_json(silent=True) or {}

    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not name or not email or len(password) < 6:
        return jsonify({
            "error": "Enter your name, email and a password with at least 6 characters."
        }), 400

    conn = get_connection()

    try:
        with conn.cursor() as cur:

            cur.execute(
                """INSERT INTO users
                (name,email,password_hash,role)
                VALUES (%s,%s,%s,'user')""",
                (name, email, generate_password_hash(password))
            )

            user_id = cur.lastrowid

        conn.commit()

        session.update(
            user_id=user_id,
            name=name,
            email=email,
            role="user"
        )

        return jsonify({
            "message": "Account created.",
            "user": current_user()
        })

    except pymysql.err.IntegrityError:
        conn.rollback()
        return jsonify({
            "error": "This email is already registered."
        }), 409

    finally:
        conn.close()


@app.post("/api/auth/login")
def login():

    data = request.get_json(silent=True) or {}

    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    conn = get_connection()

    try:
        with conn.cursor() as cur:

            cur.execute(
                "SELECT * FROM users WHERE email=%s",
                (email,)
            )

            user = cur.fetchone()

        if not user or not check_password_hash(
            user["password_hash"], password
        ):
            return jsonify({
                "error": "Invalid email or password."
            }), 401

        session.update(
            user_id=user["id"],
            name=user["name"],
            email=user["email"],
            role=user["role"]
        )

        return jsonify({
            "message": "Login successful.",
            "user": current_user()
        })

    finally:
        conn.close()


@app.get("/api/auth/me")
def me():
    return jsonify({"user": current_user()})


@app.post("/api/auth/logout")
def logout():
    session.clear()
    return jsonify({"message": "Logged out."})


@app.post("/api/products")
@admin_required
def add_product():

    data = request.get_json(silent=True) or {}

    try:
        name = (data.get("name") or "").strip()
        description = (data.get("description") or "").strip()
        price = float(data.get("price"))
        stock = int(data.get("stock"))
        image_url = (data.get("image_url") or "").strip()

        if not name or price < 0 or stock < 0:
            raise ValueError()

    except (TypeError, ValueError):
        return jsonify({
            "error": "Enter a product name, valid price and stock."
        }), 400

    conn = get_connection()

    try:
        with conn.cursor() as cur:

            cur.execute(
                """INSERT INTO products
                (name,description,price,image_url,stock)
                VALUES (%s,%s,%s,%s,%s)""",
                (name, description, price, image_url, stock)
            )

            product_id = cur.lastrowid

        conn.commit()

        return jsonify({
            "message": "Product added.",
            "id": product_id
        }), 201

    finally:
        conn.close()


@app.put("/api/products/<int:product_id>")
@admin_required
def update_product(product_id):

    data = request.get_json(silent=True) or {}

    try:
        name = (data.get("name") or "").strip()
        price = float(data.get("price"))
        stock = int(data.get("stock"))

        if not name or price < 0 or stock < 0:
            raise ValueError()

    except (TypeError, ValueError):
        return jsonify({
            "error": "Enter a valid name, price and stock."
        }), 400

    conn = get_connection()

    try:
        with conn.cursor() as cur:

            cur.execute(
                """UPDATE products
                SET name=%s, description=%s, price=%s,
                image_url=%s, stock=%s WHERE id=%s""",
                (
                    name,
                    data.get("description", ""),
                    price,
                    data.get("image_url", ""),
                    stock,
                    product_id
                )
            )

            if cur.rowcount == 0:
                return jsonify({
                    "error": "Product not found."
                }), 404

        conn.commit()

        return jsonify({"message": "Product updated."})

    finally:
        conn.close()


@app.delete("/api/products/<int:product_id>")
@admin_required
def delete_product(product_id):

    conn = get_connection()

    try:
        with conn.cursor() as cur:

            cur.execute(
                "DELETE FROM products WHERE id=%s",
                (product_id,)
            )

            if cur.rowcount == 0:
                return jsonify({
                    "error": "Product not found."
                }), 404

        conn.commit()

        return jsonify({"message": "Product deleted."})

    except pymysql.err.IntegrityError:
        conn.rollback()

        return jsonify({
            "error": "This product is part of an existing order and cannot be deleted."
        }), 409

    finally:
        conn.close()


@app.post("/api/orders")
@login_required
def checkout():

    data = request.get_json(silent=True) or {}
    items = data.get("items") or []

    if not items:
        return jsonify({"error": "Your cart is empty."}), 400

    conn = get_connection()

    try:
        with conn.cursor() as cur:

            total = 0
            validated = []

            for item in items:

                product_id = int(item.get("product_id", 0))
                quantity = int(item.get("quantity", 0))

                if quantity < 1:
                    raise ValueError("Invalid quantity.")

                cur.execute(
                    "SELECT * FROM products WHERE id=%s FOR UPDATE",
                    (product_id,)
                )

                product = cur.fetchone()

                if not product or product["stock"] < quantity:
                    raise ValueError(
                        "Product unavailable or insufficient stock."
                    )

                price = float(product["price"])
                total += price * quantity

                validated.append((product, quantity, price))

            cur.execute(
                "INSERT INTO orders (user_id,total) VALUES (%s,%s)",
                (session["user_id"], total)
            )

            order_id = cur.lastrowid

            for product, quantity, price in validated:

                cur.execute(
                    """INSERT INTO order_items
                    (order_id,product_id,product_name,quantity,price)
                    VALUES (%s,%s,%s,%s,%s)""",
                    (
                        order_id,
                        product["id"],
                        product["name"],
                        quantity,
                        price
                    )
                )

                cur.execute(
                    "UPDATE products SET stock=stock-%s WHERE id=%s",
                    (quantity, product["id"])
                )

        conn.commit()

        return jsonify({
            "message": "Order placed successfully.",
            "order_id": order_id
        }), 201

    except (ValueError, TypeError) as e:
        conn.rollback()
        return jsonify({"error": str(e) or "Invalid cart."}), 400

    finally:
        conn.close()


@app.get("/api/orders")
@login_required
def list_orders():

    conn = get_connection()

    try:
        with conn.cursor() as cur:

            if session.get("role") == "admin":

                cur.execute("""
                    SELECT o.*, u.name AS customer_name,
                    u.email AS customer_email
                    FROM orders o
                    JOIN users u ON u.id=o.user_id
                    ORDER BY o.id DESC
                """)

            else:
                cur.execute(
                    "SELECT * FROM orders WHERE user_id=%s ORDER BY id DESC",
                    (session["user_id"],)
                )

            orders = cur.fetchall()

            for order in orders:
                cur.execute(
                    """SELECT product_name,quantity,price
                    FROM order_items WHERE order_id=%s""",
                    (order["id"],)
                )

                order["items"] = cur.fetchall()

        return jsonify(orders)

    finally:
        conn.close()


@app.patch("/api/orders/<int:order_id>/status")
@admin_required
def update_order_status(order_id):

    data = request.get_json(silent=True) or {}
    status = data.get("status")

    allowed = {
        "Placed",
        "Processing",
        "Shipped",
        "Delivered",
        "Cancelled"
    }

    if status not in allowed:
        return jsonify({
            "error": "Invalid order status."
        }), 400

    conn = get_connection()

    try:
        with conn.cursor() as cur:

            cur.execute(
                "UPDATE orders SET status=%s WHERE id=%s",
                (status, order_id)
            )

            if cur.rowcount == 0:
                return jsonify({
                    "error": "Order not found."
                }), 404

        conn.commit()

        return jsonify({
            "message": "Order status updated."
        })

    finally:
        conn.close()


if __name__ == "__main__":

    try:
        initialize_database()
        print("Database connected successfully!")

        app.run(debug=True)

    except pymysql.err.OperationalError as e:
        print("MySQL Connection Error:", e)
        print("Check your .env file and MySQL password.")
