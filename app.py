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



@app.route("/api/expenses", methods=["GET"])
@login_required
def get_expenses():
    user_id = session["user_id"]
    category = request.args.get("category", "").strip()
    month = request.args.get("month", "").strip()
    query = "SELECT * FROM expenses WHERE user_id = ? "
    params = [user_id]

    if category and category != "All":
        query += "AND category = ?"
        params.append(category)

    if month:
        query += "AND strftime('%Y-%m', expense_date) = ?" 
        params.append(month)

    query += "ORDER BY expense_date DESC, id DESC "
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
    expense_date = data.get("expense_date" ,datetime.now().strftime("%Y-%m-%d"))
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
        """ INSERT INTO expenses (user_id, title, amount, category, expense_date, is_recurring, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (user_id, title, amount,category, expense_date, is_recurring, notes)
    )
    conn.commit()
    new_id = curr.lastrowid
    conn.close()
    return jsonify({"message" : "Expense added" , "id" : new_id}) , 201

@app.route("/api/budgets", methods=["POST"])
@login_required
def set_budget():
    data = request.get_json() or {}
    category = data.get("category", "").strip()
    try:
        monthly_limit = float(data.get("monthly_limit", 0))
    except (TypeError, ValueError):
        return jsonify({"error": "Limit must be a number"}), 400

    if not category or monthly_limit <= 0:
        return jsonify({"error": "category and positive limit required"}) , 400

    conn = get_db()
    conn.execute(
        """INSERT INTO budgets (user_id, category, monthly_limit)
        VALUES(?,?,?)
        ON CONFLICT(user_id, category) DO UPDATE SET monthly_limit = excluded.monthly_limit""",
        (session["user_id"], category, monthly_limit)
    )

    conn.commit()
    conn.close()
    return jsonify({"message": "Budget saved"}), 200

@app.route("/api/summary", methods=["GET"])
@login_required
def get_summary():
    conn = get_db()
    rows = conn.execute(
        """SELECT e.category, SUM(e.amount) AS total_spent, b.monthly_limit
        FROM expenses e
        LEFT JOIN budgets b ON e.user_id = b.user_id AND e.category = b.category
        WHERE e.user_id = ?
        GROUP BY e.category""",
        (session["user_id"],)

    ).fetchall()
    conn.close()

    summary = []
    for r in rows:
        spent = r["total_spent"] or 0
        limit = r["monthly_limit"]
        alert = bool(limit and spent >= 0.8*limit)
        summary.append({
            "category" : r["category"],
            "total_spent":spent,
            "monthly_limit":limit,
            "alert": alert
        })
    return jsonify(summary), 200

