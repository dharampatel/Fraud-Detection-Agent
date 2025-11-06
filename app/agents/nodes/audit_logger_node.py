import json
import os
from datetime import datetime
from typing import Any, Dict
from app.states.agent_fraud_state import FraudState

# Log directory setup
LOG_DIR = "logs"
os.makedirs(LOG_DIR, exist_ok=True)


def _safe_json(obj: Any) -> Any:
    """Safely convert an object into a JSON-serializable form."""
    try:
        json.dumps(obj)
        return obj
    except Exception:
        return str(obj)


def audit_logger_agent(state: FraudState) -> FraudState:
    """
    Persist a structured JSON audit log of the current agent state.
    Ensures that all entries are serializable and context-rich.
    """
    print("Enter into audit_logger_agent")

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    session_id = state.get("session_id", "unknown_session")
    filename = f"fraud_audit_{session_id}_{timestamp}.json"
    path = os.path.join(LOG_DIR, filename)

    # Fields we actually want to persist (to keep log lightweight)
    include_keys = [
        "user_input",
        "analyst_output",
        "validation_result",
        "sql_result",
        "fraud_result",
        "fraud_summary",
        "extracted_params",
        "investigator_output",
        "report_markdown",
        "schema_info",
    ]

    record: Dict[str, Any] = {
        "timestamp": timestamp,
        "session_id": session_id,
        "log_version": "v2",
        "metadata": {
            "source": "fraud_detection_pipeline",
            "agent_sequence": [
                "data_analyst_agent",
                "fraud_detection_agent",
                "fraud_investigator_agent",
                "report_generator_agent",
                "audit_logger_agent",
            ],
        },
        "state_snapshot": {
            key: _safe_json(state.get(key)) for key in include_keys if key in state
        },
    }

    # Write the log safely
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(record, f, indent=2, ensure_ascii=False)
        state["audit_log_path"] = path
        print(f"✅ Audit log saved to: {path}")
    except Exception as e:
        print(f"❌ Failed to save audit log: {e}")
        state["audit_log_path"] = None

    return state
