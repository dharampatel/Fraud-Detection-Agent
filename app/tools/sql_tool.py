from typing import Dict, Any, Optional
import sqlite3
import logging
from langchain.tools import tool
from app.config import DB_PATH
from app.tools.sql_validator_tool import validate_sql_query


@tool
def execute_sql(sql: str, db_path: Optional[str] = None) -> Dict[str, Any]:
    """
    Execute a read-only SQL query on SQLite and return structured results.
    Internally validates the SQL via validate_sql_query before execution.
    """
    db = db_path or DB_PATH
    logging.info(f"Requested SQL execution on DB: {db}")

    # Validate first
    validation = validate_sql_query.invoke(sql)
    if not validation.get("is_safe"):
        return {
            "success": False,
            "error": "Validation failed: " + "; ".join(validation.get("issues", [])),
            "rows": [],
            "columns": [],
            "row_count": 0,
        }

    # Ensure query starts with allowed keywords (defense in depth)
    lower = sql.strip().lower()
    if not (lower.startswith("select") or lower.startswith("with") or lower.startswith("explain")):
        return {
            "success": False,
            "error": "Unsafe SQL: only SELECT/WITH/EXPLAIN allowed",
            "rows": [],
            "columns": [],
            "row_count": 0,
        }

    conn = sqlite3.connect(db)
    try:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute(sql)
        rows = [dict(r) for r in cur.fetchall()]
        cols = [c[0] for c in cur.description] if cur.description else []
        return {
            "success": True,
            "error": None,
            "rows": rows,
            "columns": cols,
            "row_count": len(rows),
        }
    except Exception as e:
        logging.exception("SQL execution failed")
        return {
            "success": False,
            "error": str(e),
            "rows": [],
            "columns": [],
            "row_count": 0,
        }
    finally:
        try:
            conn.close()
        except Exception:
            pass
