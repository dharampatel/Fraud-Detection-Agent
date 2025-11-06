from langchain.tools import tool
from typing import Dict, Any, Optional
import sqlite3
import logging
from app.config import DB_PATH

@tool
def get_schema_context(db_path: Optional[str] = None) -> Dict[str, Any]:
    """
    Retrieve database schema details. Accepts optional db_path override.
    """
    db = db_path or DB_PATH
    logging.info(f"Schema context requested for DB: {db}")

    conn = sqlite3.connect(db)
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT sql FROM sqlite_master
            WHERE type IN ('table','index','view') AND sql IS NOT NULL;
        """)
        ddls = [r[0] for r in cur.fetchall() if r[0]]
        ddl_text = "\n\n".join(ddls)

        cur.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [r[0] for r in cur.fetchall()]

        tables_info = {}
        for table in tables:
            cur.execute(f"PRAGMA table_info('{table}');")
            columns = [
                {
                    "cid": r[0],
                    "name": r[1],
                    "type": r[2],
                    "notnull": bool(r[3]),
                    "default": r[4],
                    "pk": bool(r[5]),
                }
                for r in cur.fetchall()
            ]
            tables_info[table] = columns

        return {
            "db_path": db,
            "schema_context": ddl_text,
            "tables": tables,
            "tables_info": tables_info,
        }
    except Exception as e:
        logging.exception("Error while reading database schema.")
        return {
            "error": str(e),
            "db_path": db,
            "schema_context": "",
            "tables": [],
            "tables_info": {},
        }
    finally:
        conn.close()
