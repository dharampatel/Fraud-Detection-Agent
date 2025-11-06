import sqlite3
from pathlib import Path
from datetime import datetime, timedelta

# Path to your SQLite database
DB_PATH = Path("finance.db")

def query_recent_transactions(min_amount: float = 1000.0, days_window: int = 30, limit: int = 50):
    """
    Fetch transactions above `min_amount` within the last `days_window` days.
    Returns raw database rows as dictionaries.
    """
    if not DB_PATH.exists():
        print(f"❌ Database not found: {DB_PATH.resolve()}")
        return []

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    # Calculate cutoff date
    cutoff_date = (datetime.now() - timedelta(days=days_window)).strftime("%Y-%m-%d")

    query = """
        SELECT *
        FROM transactions
        WHERE ABS(amount) > ?
        AND date >= ?
        ORDER BY date DESC
        LIMIT ?;
    """

    cur.execute(query, (min_amount, cutoff_date, limit))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()

    return rows


if __name__ == "__main__":
    min_amount = 1000.0
    days_window = 30 * 6

    print(f"\n🔍 Fetching transactions > ${min_amount} from the last {days_window} days...\n")

    results = query_recent_transactions(min_amount, days_window)

    if results:
        print(f"✅ Found {len(results)} transactions:\n")
        for row in results:
            print(row)
    else:
        print("⚠️ No transactions found for the given filters.")
