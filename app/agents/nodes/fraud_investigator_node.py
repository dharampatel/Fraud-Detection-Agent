import json
from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import PromptTemplate
from pydantic import BaseModel, Field
from app.config import llm
from app.states.agent_fraud_state import FraudState


class InvestigatorOutput(BaseModel):
    findings: str = Field(default="", description="What was found during the investigation")
    next_steps: str = Field(default="", description="Recommended actions")
    risk_level: str = Field(default="Moderate", description="Risk rating: Low / Moderate / High")


# ✅ Robust Pydantic parser setup
investigator_parser = PydanticOutputParser(pydantic_object=InvestigatorOutput)

investigator_prompt = PromptTemplate(
    template=(
        "You are a Fraud Investigator.\n"
        "Analyze the fraud detection output below. Provide a concise and correct response.\n"
        "CRITICAL: Return ONLY valid JSON in the required structure.\n\n"
        "{format_instructions}\n\n"
        "Fraud Summary:\n{summary}"
    ),
    input_variables=["summary"],
    partial_variables={"format_instructions": investigator_parser.get_format_instructions()},
)


def fraud_investigator_agent(state: FraudState) -> FraudState:
    print("Enter into fraud_investigator_agent")

    summary = state.get("fraud_summary") or state.get("fraud_result", {}).get("summary", {})
    formatted_summary = json.dumps(summary, ensure_ascii=False)

    _prompt = investigator_prompt.format_prompt(summary=formatted_summary)

    try:
        llm_output = llm.invoke(_prompt.to_string())
        raw_output = llm_output.content if hasattr(llm_output, "content") else str(llm_output)

        print("🔍 Investigator Raw Output:", raw_output[:200], "...")

        # ✅ Parse LLM response
        parsed = investigator_parser.parse(raw_output)

    except Exception as e:
        print(f"⚠️ Investigator parsing failed: {e}")
        parsed = InvestigatorOutput(
            findings="Error parsing model output — fallback result.",
            next_steps="Retry query or inspect fraud detection results.",
            risk_level="Unknown"
        )

    state["investigator_output"] = parsed.model_dump()

    print(f"fraud_investigator_agent → investigator_output: {state['investigator_output']}")
    return state
