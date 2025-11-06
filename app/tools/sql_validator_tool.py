from langchain.tools import tool
from typing import Dict, Any, List
import re
import logging

@tool
def validate_sql_query(sql: str) -> Dict[str, Any]:
    """
    Validate that the SQL is read-only and safe to execute.

    Returns a dict:
      {
        "is_safe": bool,
        "issues": List[str],
        "sanitized_sql": str,
        "message": str
      }
    """
    logging.info("Validating SQL query.")

    if not sql or not isinstance(sql, str):
        return {
            "is_safe": False,
            "issues": ["Empty or invalid SQL string"],
            "sanitized_sql": "",
            "message": "No SQL provided.",
        }

    # Keep original but operate on normalized lowercase for checks
    sanitized_sql = sql.strip()
    lower = re.sub(r"--.*", "", sanitized_sql).strip().lower()

    issues: List[str] = []

    # Must start with SELECT / WITH / EXPLAIN
    if not lower.startswith(("select", "with", "explain")):
        issues.append("Query must start with SELECT, WITH, or EXPLAIN.")

    # Disallowed DDL/DML keywords
    forbidden = [
        "insert", "update", "delete", "drop", "alter", "create",
        "truncate", "replace", "attach", "detach", "vacuum", "grant", "revoke"
    ]
    forbidden_pattern = r"\b(" + "|".join(map(re.escape, forbidden)) + r")\b"
    found = re.findall(forbidden_pattern, lower)
    if found:
        issues.append("Disallowed keywords detected: " + ", ".join(sorted(set(found))))

    # Semicolons — prevent stacked statements like: SELECT 1; DROP TABLE x;
    # Allow a trailing single semicolon only if it's at the very end.
    if ";" in lower:
        # Remove a single trailing semicolon then check again
        if not lower.rstrip().endswith(";"):
            issues.append("Multiple statements or semicolons detected.")
        else:
            # more strict: ensure there's only one semicolon and it's trailing
            if lower.count(";") > 1:
                issues.append("Multiple statements detected (more than one semicolon).")
            else:
                # strip trailing ; for subsequent checks
                lower = lower.rstrip().rstrip(";")

    # Block block comments (/* ... */) which can be used to obfuscate payloads
    if re.search(r"/\*.*?\*/", sanitized_sql, flags=re.DOTALL):
        issues.append("Block comments detected (/* ... */) — disallowed for safety.")

    is_safe = len(issues) == 0
    message = "SQL query is safe for read-only execution." if is_safe else "SQL query is unsafe."

    logging.info(f"Validation result: is_safe={is_safe} issues={issues}")
    return {
        "is_safe": is_safe,
        "issues": issues,
        "sanitized_sql": sanitized_sql,
        "message": message,
    }
