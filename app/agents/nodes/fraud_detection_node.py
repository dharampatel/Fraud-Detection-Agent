from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import PromptTemplate
from pydantic import BaseModel, Field
from typing import List
from app.tools.fraud_tool import combined_fraud_detector
from app.config import llm
from app.states.agent_fraud_state import FraudState


class FraudQueryParams(BaseModel):
    """Parameters extracted from natural language query for fraud detection."""
    min_amount: float = Field(default=10000.0, description="Minimum transaction amount")
    days_window: int = Field(default=30, description="Lookback period in days")
    suspicious_categories: List[str] = Field(
        default_factory=lambda: ["luxury", "misc", "insurance", "investment"],
        description="Categories likely to indicate fraud"
    )
    description: str = Field(default="Detect high-value suspicious transactions.")


# --- Parser and prompt setup ---
parser = PydanticOutputParser(pydantic_object=FraudQueryParams)

prompt = PromptTemplate(
    template=(
        "You are a financial data interpreter.\n"
        "Extract structured parameters for fraud detection from the user query below.\n"
        "Format your response exactly as specified:\n\n"
        "{format_instructions}\n\n"
        "User query: {query}"
    ),
    input_variables=["query"],
    partial_variables={"format_instructions": parser.get_format_instructions()},
)


def fraud_detection_agent(state: FraudState) -> FraudState:
    print("Enter into fraud_detection_agent")

    query = state.get("user_input", "")
    print(f"🧠 [FraudDetectionNode] received query: {query}")

    # --- Step 1: Extract structured parameters from user query ---
    _prompt = prompt.format_prompt(query=query)

    try:
        llm_output = llm.invoke(_prompt.to_string())
        output_text = (
            llm_output.content if hasattr(llm_output, "content") else str(llm_output)
        )
        extracted = parser.parse(output_text)
    except Exception as e:
        print(f"⚠️ LLM parsing failed: {e}. Using defaults.")
        extracted = FraudQueryParams()

    extracted_dict = extracted.model_dump()
    print(f"💰 Extracted parameters: {extracted_dict}")

    # --- Step 2: Check for SQL query results from Data Analyst Node ---
    sql_result = state.get("sql_result", {})
    db_rows = sql_result.get("rows") if isinstance(sql_result, dict) else None

    # --- Step 3: Run fraud detection ---
    if db_rows and len(db_rows) > 0:
        print(f"📊 Using {len(db_rows)} SQL result rows for fraud detection.")
        fraud = combined_fraud_detector.invoke({
            "transactions": db_rows,
            **extracted_dict,
            "z_thresh": 2.0,
            "iqr_multiplier": 1.5,
        })
    else:
        print("⚠️ No SQL results found. Running standalone fraud detector.")
        fraud = combined_fraud_detector.invoke({
            **extracted_dict,
            "z_thresh": 2.0,
            "iqr_multiplier": 1.5,
        })

    # --- Step 4: Store outputs in state ---
    state["fraud_result"] = fraud
    state["fraud_summary"] = fraud.get("summary", {})
    state["extracted_params"] = extracted_dict

    print(f"fraud_detection_agent- fraud_result: {state['fraud_result']}")
    print(f"fraud_detection_agent- fraud_summary: {state['fraud_summary']}")
    print(f"fraud_detection_agent- extracted_params: {state['extracted_params']}")

    return state
