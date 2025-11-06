from typing import TypedDict, Optional, Dict, Any


class FraudState(TypedDict):
    """
    Shared state object passed between graph nodes in the fraud detection pipeline.
    Each node reads from and writes to this state dictionary.
    """

    # Input and context
    session_id:Optional[str]
    user_input: str                                   # Original user query or instruction
    schema_info: Optional[Dict[str, Any]]             # Schema context from DB (via get_schema_context)

    #  SQL processing
    validation_result: Optional[Dict[str, Any]]       # SQL validation response
    sql_result: Optional[Dict[str, Any]]              # Executed SQL result (if safe)

    # Fraud detection
    extracted_params: Optional[Dict[str, Any]]        # Parameters extracted from user query (via LLM)
    fraud_result: Optional[Dict[str, Any]]            # Full fraud detection tool output
    fraud_summary: Optional[Dict[str, Any]]           # Summary of fraud detection results

    # Agent outputs
    analyst_output: Optional[str]                     # Response from data_analyst_node
    investigator_output: Optional[str]                # Response from fraud_investigator_node
    report_markdown: Optional[str]                    # Markdown report (fraud summary)

    # Logging / audit
    audit_log_path: Optional[str]                     # Path to saved audit log file

