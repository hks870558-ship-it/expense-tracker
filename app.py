import csv
import io
import os 
import sqlite3
from datetime import datetime
from functools import wraps
from flask import (
    Flask, render_template, request, jsonify,
    session,Response
)

from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-expense-tracker-2026")
DB_PATH = os.environ.get("EXPENSE_DB_PATH", "expense.db")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_key = ON;")
    return conn

def init_db ():
    with open("expense.sql", "r", encoding="utf-8") as f:
        schema = f.read()
    conn = get_db()
    conn.executescript(schema)
    conn.commit()
    conn.close()

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({"error": "Authentication required"}), 401
        return fn(*args, **kwargs)
    return wrapper


@app.route("/")
def index():
    return render_template("index.html")

#---------------------------AUTH ROUTES -----------------------------------

@app.route("/api/register", methods=["POST"])
def register():
    data = request.get_json() or {}
    username = data.get("username", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not username or not email or len(password) < 6 :
        return jsonify({"error": "Valid username, email and 6+ char password required"}), 400

    pw_hash = generate_password_hash(password)

    conn = get_db()

    try:
        cur = conn.execute(
            "INSERT INTO users (username, email, password_hash) VALUES (?, ?,?)",
            (username, email, pw_hash)
        )
        conn.commit()
        session["user_id"] = cur.lastrowid
        session["username"] = username
        return jsonify({"message": "Registered successfully", "username": username}), 201
    except sqlite3.IntegrityError:
        return jsonify({"message":"Username or email already exists"}), 409
    
    finally:
        conn.close()

@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    conn.close()

    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Invalid email or password"}), 401

    session["user_id"] = user["id"]
    session["username"] = user["username"]
    return jsonify({"message": "Login successful", "username": user["username"]})

@app.route("/api/expenses", methods=["GET", "POST"])
@login_required
def manage_expenses():
    conn = get_db()
    if request.method == "POST":
        data = request.get_json() or {}
        title = data.get("title", "").strip()
        amount = float(data.get("amount" , 0))
        category = data.get("category", "General").strip()
        expense_date = data.get("exepense_date", "")
        is_recurring = 1 if data.get("is_recurring") else 0

        if not title or amount <= 0 or not expense_date:
            conn.close()
            return jsonify({"error": "Title, positivr amount, and data required"}), 400
        conn.execute(
            "INSERT INTO expenses (user_id, title,amount,category, expense_data, is recurring)"
        )

        conn.commit()
        conn.close()
        return jsonify({"message": "expense added"}), 201

    rows = conn.execute(
        "SELECT * From expenses WHERE user_id = ? ORDER BY expense_date DESC",
        (session["user_id"],)

    ).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows]), 200

@app.route("/api/expenses", methods=["GET"])
@login_required
def get_expenses():
    user_id = session["user_id"]
    category = request.args.get("category", "").strip()
    month = request.args.get("months", "").strip()
    query += "SELECT * FROM expenses WHERE user_id = ? "
    params = [user_id]

    if category and category != "All":
        query += "AND category = ?"
        params.append(category)

    if month:
        query += "AND strftime('%Y-%m', expense_date) = ?" 
        params.append(month)

    query += "ORDER BY expense_date DESC, id DSEC "
    conn = get_db()
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route("/api/expenses",methods=["POST"])
@login_required
def add_expenses():
    user_id = session["user_id"]
    data = request.get_json() or {}
    title = data.get("title", "").strip()
    category = data.get("category", "General").strip()
    expense_date = data.get("expense_data" ,datetime.now().strftime("%Y-%m-%d"))
    is_recurring = 1 if data.get("is_recurring") else 0
    notes = data.get("notes", "").strip()

    try :
        amount = float(data.get("amount", 0))
    except (TypeError, ValueError):
        return jsonify({"eror": "Amount must be a number"}), 400
    if not title or amount <= 0:
        return jsonify({"eror": "Title and positive amount are required"}), 400

    conn = get_db()
    curr = conn.execute(
        """ INSERT INTO expenses (user_id, title, amount, category, expenses_date, is_rucurring, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (user_id, title, amount,category, expense_date, is_recurring, notes)
    )
    conn.commit()
    
