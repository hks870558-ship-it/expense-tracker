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