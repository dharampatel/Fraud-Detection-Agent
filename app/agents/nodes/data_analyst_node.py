from typing import Optional

from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import PromptTemplate
from pydantic import BaseModel, Field
from app.tools.sql_validator_tool import validate_sql_query
from app.config import llm
from app.tools.schema_tool import get_schema_context
from app.tools.sql_tool import execute_sql
from app.states.agent_fraud_state import FraudState


class AnalystOutput(BaseModel):
    """Structured output for Data Analyst LLM response."""
    validation_summary: str = Field(default="", description="High-level reasoning of SQL validation.")
    sql_safe: bool = Field(default=False, description="Whether the SQL query is safe to execute.")
    sql_suggestion: Optional[str] = Field(default=None, description="Rewritten or validated SQL query.")
    reasoning: str = Field(default="", description="Analyst's thought process.")


# -------------------------------
# Prompt + Parser setup
# -------------------------------
analyst_parser = PydanticOutputParser(pydantic_object=AnalystOutput)

analyst_prompt = PromptTemplate(
    template=(
        "You are a Data Analyst responsible for validating and preparing SQL queries for safe execution.\n"
        "You must always return your answer in the following format:\n\n"
        "{format_instructions}\n\n"
        "User input: {query}"
    ),
    input_variables=["query"],
    partial_variables={"format_instructions": analyst_parser.get_format_instructions()},
)


# -------------------------------
# Data Analyst Agent Function
# -------------------------------
def data_analyst_agent(state: FraudState) -> FraudState:
    print("Enter into data_analyst_agent")

    query = state.get("user_input", "")
    _prompt = analyst_prompt.format_prompt(query=query)

    try:
        llm_output = llm.invoke(_prompt.to_string())
        output_text = llm_output.content if hasattr(llm_output, "content") else str(llm_output)
        parsed = analyst_parser.parse(output_text)
    except Exception as e:
        print(f"⚠️ Analyst parsing failed: {e}")
        parsed = AnalystOutput()

    # -------------------------------
    # Execute SQL only if validated
    # -------------------------------
    validation = None
    sql_result = None

    if parsed.sql_safe and parsed.sql_suggestion:
        validation = validate_sql_query.invoke(parsed.sql_suggestion)
        if validation.get("is_safe"):
            sql_result = execute_sql.invoke({"sql": parsed.sql_suggestion})
        else:
            sql_result = {"error": "Unsafe SQL detected", "validation": validation}
    else:
        print("⚠️ SQL execution skipped — query not marked safe by LLM.")

    # -------------------------------
    # Update state
    # -------------------------------
    state["analyst_output"] = parsed.model_dump()
    state["validation_result"] = validation
    state["sql_result"] = sql_result
    state["schema_info"] = get_schema_context.invoke({})

    print(f"data_analyst_agent → analyst_output: {state['analyst_output']}")
    print(f"data_analyst_agent → validation_result: {validation}")
    print(f"data_analyst_agent → sql_result: {sql_result}")
    print(f"data_analyst_agent → schema_info: {state['schema_info']}")

    return state
