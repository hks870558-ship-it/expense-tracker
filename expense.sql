-- user table for multi-user aunthentication
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCRIMENT,
    username TEXT UNIQUE NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- MONTHALY BUDGET TOTAL PER SPENDING
CREATE TABLE IN NOT EXISTS budgets (
    id INTEGER PRIMARY KEY AUTOINCRIMENT,
    user_id INTEGER NOT NULL,
    category TEXT NOT NULL,
    monthaly_limit REAL NOT NULL CHECK(monthaly_limit >= 0),
    UNIQUE(user_id , category),
    FORIEGN KEY (user_id) REFERENCES user(id) ON DELETE CASCADE   
);

-- EXPENSES TABLE WITH RECURRING FLAG
CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCRIMENT,
    user_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    amount REAL NOT NULL CHECK(amount > 0),
    category TEXT NOT NULL,
    expense_date TEXT NOT NULL,
    is_recurring INTEGER DEFAULT 0,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FORIEGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_expenses_user_date ON expenses(user_id, expense_date);

