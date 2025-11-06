"""
seed_finance_db.py
Creates `finance.db` (SQLite) and populates tables with synthetic data.
Each table will have 2000+ rows (configurable via constants below).
"""

import sqlite3
import random
from datetime import datetime, timedelta
from faker import Faker
import numpy as np

# --- CONFIG: change counts if needed ---
NUM_USERS = 200
NUM_ACCOUNTS = 200
NUM_MERCHANTS = 200
NUM_TRANSACTIONS = 300         # transactions should be plentiful
NUM_PORTFOLIOS = 200
NUM_HOLDINGS = 250
NUM_ASSETS = 120                # number of unique assets
NUM_MARKET_PRICE_ROWS = 360   # time series rows (>=2000)
NUM_BUDGETS = 220
NUM_AUDIT_LOGS = 220
NUM_FRAUD_LABELS = 200          # labeled suspicious transactions (optional)

DB_PATH = "db/finance.db"
fake = Faker()
random.seed(42)
np.random.seed(42)

CATEGORIES = [
    "Groceries", "Travel", "Food", "Utilities", "Rent", "Salary",
    "Entertainment", "Healthcare", "Supplies", "Transport", "Investment",
    "Insurance", "Education", "Misc"
]
ACCOUNT_TYPES = ["checking", "savings", "credit", "investment"]
ASSET_SECTORS = ["Technology", "Healthcare", "Finance", "Energy", "Consumer", "Industrial"]


def create_schema(conn):
    cur = conn.cursor()

    cur.executescript("""
    PRAGMA foreign_keys = ON;

    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        name TEXT,
        email TEXT UNIQUE,
        created_at TEXT
    );

    CREATE TABLE IF NOT EXISTS accounts (
        account_id INTEGER PRIMARY KEY,
        user_id INTEGER,
        account_type TEXT,
        currency TEXT,
        balance REAL,
        created_at TEXT,
        FOREIGN KEY(user_id) REFERENCES users(user_id)
    );

    CREATE TABLE IF NOT EXISTS merchants (
        merchant_id INTEGER PRIMARY KEY,
        name TEXT,
        category TEXT,
        country TEXT
    );

    CREATE TABLE IF NOT EXISTS transactions (
        transaction_id INTEGER PRIMARY KEY,
        user_id INTEGER,
        account_id INTEGER,
        merchant_id INTEGER,
        date TEXT,
        amount REAL,
        category TEXT,
        description TEXT,
        is_flagged INTEGER DEFAULT 0,
        FOREIGN KEY(user_id) REFERENCES users(user_id),
        FOREIGN KEY(account_id) REFERENCES accounts(account_id),
        FOREIGN KEY(merchant_id) REFERENCES merchants(merchant_id)
    );

    CREATE TABLE IF NOT EXISTS portfolios (
        portfolio_id INTEGER PRIMARY KEY,
        user_id INTEGER,
        name TEXT,
        created_at TEXT,
        FOREIGN KEY(user_id) REFERENCES users(user_id)
    );

    CREATE TABLE IF NOT EXISTS holdings (
        holding_id INTEGER PRIMARY KEY,
        portfolio_id INTEGER,
        asset_symbol TEXT,
        quantity REAL,
        avg_price REAL,
        sector TEXT,
        FOREIGN KEY(portfolio_id) REFERENCES portfolios(portfolio_id)
    );

    CREATE TABLE IF NOT EXISTS market_prices (
        mp_id INTEGER PRIMARY KEY,
        asset_symbol TEXT,
        price_date TEXT,
        close_price REAL
    );

    CREATE TABLE IF NOT EXISTS budgets (
        budget_id INTEGER PRIMARY KEY,
        user_id INTEGER,
        category TEXT,
        period_start TEXT,
        period_end TEXT,
        amount REAL,
        FOREIGN KEY(user_id) REFERENCES users(user_id)
    );

    CREATE TABLE IF NOT EXISTS audit_logs (
        log_id INTEGER PRIMARY KEY,
        user_id INTEGER,
        action TEXT,
        query_text TEXT,
        timestamp TEXT
    );

    CREATE TABLE IF NOT EXISTS fraud_labels (
        fraud_id INTEGER PRIMARY KEY,
        transaction_id INTEGER,
        label TEXT,
        reason TEXT,
        FOREIGN KEY(transaction_id) REFERENCES transactions(transaction_id)
    );
    """)
    conn.commit()


def seed_users(conn):
    cur = conn.cursor()
    rows = []
    now = datetime.utcnow()
    for i in range(NUM_USERS):
        name = fake.name()
        email = f"user{i+1}.{fake.user_name()}@example.com"
        created = (now - timedelta(days=random.randint(0, 365*3))).isoformat()
        rows.append((name, email, created))
    cur.executemany("INSERT INTO users (name, email, created_at) VALUES (?, ?, ?);", rows)
    conn.commit()


def seed_accounts(conn):
    cur = conn.cursor()
    rows = []
    for i in range(NUM_ACCOUNTS):
        user_id = random.randint(1, NUM_USERS)
        acct_type = random.choice(ACCOUNT_TYPES)
        currency = random.choice(["USD", "EUR", "GBP", "INR"])
        balance = round(random.uniform(0, 20000), 2)
        created = (datetime.utcnow() - timedelta(days=random.randint(0, 365*3))).isoformat()
        rows.append((user_id, acct_type, currency, balance, created))
    cur.executemany("INSERT INTO accounts (user_id, account_type, currency, balance, created_at) VALUES (?, ?, ?, ?, ?);", rows)
    conn.commit()


def seed_merchants(conn):
    cur = conn.cursor()
    rows = []
    for i in range(NUM_MERCHANTS):
        name = fake.company()
        category = random.choice(CATEGORIES)
        country = fake.country()
        rows.append((name, category, country))
    cur.executemany("INSERT INTO merchants (name, category, country) VALUES (?, ?, ?);", rows)
    conn.commit()


def seed_transactions(conn):
    cur = conn.cursor()
    rows = []
    start_date = datetime(2023, 1, 1)
    for i in range(NUM_TRANSACTIONS):
        user_id = random.randint(1, NUM_USERS)
        account_id = random.randint(1, NUM_ACCOUNTS)
        merchant_id = random.randint(1, NUM_MERCHANTS)
        # random date in last 2.5 years
        date = start_date + timedelta(days=random.randint(0, 900))
        # amounts: salary/income negative amount to indicate credit
        category = random.choice(CATEGORIES)
        if category == "Salary":
            amount = round(-1 * random.uniform(3000, 10000), 2)
        elif category == "Investment":
            # investments could be larger
            amount = round(random.uniform(100, 5000), 2)
        else:
            # expenses
            amount = round(random.uniform(5, 1500), 2)
        description = fake.sentence(nb_words=6)
        # small chance flagged suspicious
        is_flagged = 1 if random.random() < 0.01 else 0
        rows.append((user_id, account_id, merchant_id, date.isoformat(), amount, category, description, is_flagged))
        if len(rows) >= 1000:
            cur.executemany("INSERT INTO transactions (user_id, account_id, merchant_id, date, amount, category, description, is_flagged) VALUES (?, ?, ?, ?, ?, ?, ?, ?);", rows)
            rows = []
    if rows:
        cur.executemany("INSERT INTO transactions (user_id, account_id, merchant_id, date, amount, category, description, is_flagged) VALUES (?, ?, ?, ?, ?, ?, ?, ?);", rows)
    conn.commit()


def seed_portfolios(conn):
    cur = conn.cursor()
    rows = []
    for i in range(NUM_PORTFOLIOS):
        user_id = random.randint(1, NUM_USERS)
        name = f"{fake.word().capitalize()} Portfolio"
        created = (datetime.utcnow() - timedelta(days=random.randint(0, 365))).isoformat()
        rows.append((user_id, name, created))
    cur.executemany("INSERT INTO portfolios (user_id, name, created_at) VALUES (?, ?, ?);", rows)
    conn.commit()


def seed_holdings(conn):
    cur = conn.cursor()
    rows = []
    # create a pool of asset symbols
    assets = [f"ASSET{str(i).zfill(3)}" for i in range(1, NUM_ASSETS + 1)]
    for i in range(NUM_HOLDINGS):
        portfolio_id = random.randint(1, NUM_PORTFOLIOS)
        asset = random.choice(assets)
        quantity = round(random.uniform(1, 1000), 2)
        avg_price = round(random.uniform(1, 500), 2)
        sector = random.choice(ASSET_SECTORS)
        rows.append((portfolio_id, asset, quantity, avg_price, sector))
        if len(rows) >= 1000:
            cur.executemany("INSERT INTO holdings (portfolio_id, asset_symbol, quantity, avg_price, sector) VALUES (?, ?, ?, ?, ?);", rows)
            rows = []
    if rows:
        cur.executemany("INSERT INTO holdings (portfolio_id, asset_symbol, quantity, avg_price, sector) VALUES (?, ?, ?, ?, ?);", rows)
    conn.commit()


def seed_market_prices(conn):
    cur = conn.cursor()
    rows = []
    assets = [f"ASSET{str(i).zfill(3)}" for i in range(1, NUM_ASSETS + 1)]
    base_date = datetime(2024, 1, 1)
    # create NUM_MARKET_PRICE_ROWS rows by iterating assets + dates
    i = 0
    while i < NUM_MARKET_PRICE_ROWS:
        asset = random.choice(assets)
        date = base_date + timedelta(days=random.randint(0, 730))  # date within ~2 years
        price = round(random.uniform(1, 1000), 2)
        rows.append((asset, date.isoformat(), price))
        i += 1
        if len(rows) >= 1000:
            cur.executemany("INSERT INTO market_prices (asset_symbol, price_date, close_price) VALUES (?, ?, ?);", rows)
            rows = []
    if rows:
        cur.executemany("INSERT INTO market_prices (asset_symbol, price_date, close_price) VALUES (?, ?, ?);", rows)
    conn.commit()


def seed_budgets(conn):
    cur = conn.cursor()
    rows = []
    for i in range(NUM_BUDGETS):
        user_id = random.randint(1, NUM_USERS)
        category = random.choice(CATEGORIES)
        start = datetime(2025, random.randint(1, 12), 1)
        end = start + timedelta(days=30)
        amount = round(random.uniform(100, 10000), 2)
        rows.append((user_id, category, start.isoformat(), end.isoformat(), amount))
        if len(rows) >= 1000:
            cur.executemany("INSERT INTO budgets (user_id, category, period_start, period_end, amount) VALUES (?, ?, ?, ?, ?);", rows)
            rows = []
    if rows:
        cur.executemany("INSERT INTO budgets (user_id, category, period_start, period_end, amount) VALUES (?, ?, ?, ?, ?);", rows)
    conn.commit()


def seed_audit_logs(conn):
    cur = conn.cursor()
    rows = []
    actions = ["run_query", "login", "export_csv", "visualize", "update_budget"]
    for i in range(NUM_AUDIT_LOGS):
        user_id = random.randint(1, NUM_USERS)
        action = random.choice(actions)
        query_text = fake.sentence(nb_words=8) if action == "run_query" else ""
        timestamp = (datetime.utcnow() - timedelta(days=random.randint(0, 365))).isoformat()
        rows.append((user_id, action, query_text, timestamp))
        if len(rows) >= 1000:
            cur.executemany("INSERT INTO audit_logs (user_id, action, query_text, timestamp) VALUES (?, ?, ?, ?);", rows)
            rows = []
    if rows:
        cur.executemany("INSERT INTO audit_logs (user_id, action, query_text, timestamp) VALUES (?, ?, ?, ?);", rows)
    conn.commit()


def seed_fraud_labels(conn):
    cur = conn.cursor()
    # pick some random transactions to label
    cur.execute("SELECT transaction_id FROM transactions ORDER BY RANDOM() LIMIT ?;", (NUM_FRAUD_LABELS,))
    sampled = [row[0] for row in cur.fetchall()]
    rows = []
    for tx_id in sampled:
        label = random.choice(["suspicious", "fraud", "manual_review"])
        reason = fake.sentence(nb_words=6)
        rows.append((tx_id, label, reason))
    if rows:
        cur.executemany("INSERT INTO fraud_labels (transaction_id, label, reason) VALUES (?, ?, ?);", rows)
    conn.commit()


def main():
    print("Creating DB and schema...")
    conn = sqlite3.connect(DB_PATH)
    create_schema(conn)

    print("Seeding users...")
    seed_users(conn)
    print("Seeding accounts...")
    seed_accounts(conn)
    print("Seeding merchants...")
    seed_merchants(conn)
    print("Seeding transactions (this may take a bit)...")
    seed_transactions(conn)
    print("Seeding portfolios...")
    seed_portfolios(conn)
    print("Seeding holdings...")
    seed_holdings(conn)
    print("Seeding market prices...")
    seed_market_prices(conn)
    print("Seeding budgets...")
    seed_budgets(conn)
    print("Seeding audit logs...")
    seed_audit_logs(conn)
    print("Seeding fraud labels...")
    seed_fraud_labels(conn)

    conn.close()
    print("✅ Done. Database created at:", DB_PATH)


if __name__ == "__main__":
    main()
