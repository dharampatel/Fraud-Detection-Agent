import json
from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import PromptTemplate
from pydantic import BaseModel, Field
from app.config import llm
from app.states.agent_fraud_state import FraudState


class ReportOutput(BaseModel):
    """Structured LLM output for the fraud report."""
    title: str = Field(default="Fraud Detection Report", description="Main title of the report")
    summary_text: str = Field(default="", description="High-level overview of findings")
    insights: str = Field(default="", description="Detailed insights or observations")
    recommendations: str = Field(default="", description="Recommended next steps")


# ✅ Set up parser and prompt
report_parser = PydanticOutputParser(pydantic_object=ReportOutput)

report_prompt = PromptTemplate(
    template=(
        "You are a professional Fraud Report Generator.\n"
        "Summarize the investigation results below into a clear, structured markdown report.\n"
        "⚠️ IMPORTANT: Return only valid JSON as per format instructions.\n\n"
        "{format_instructions}\n\n"
        "Fraud summary:\n{summary}"
    ),
    input_variables=["summary"],
    partial_variables={"format_instructions": report_parser.get_format_instructions()},
)


def report_generator_agent(state: FraudState) -> FraudState:
    print("Enter into report_generator_agent")

    # Prefer summarized fraud info, fallback to full detection result
    summary = state.get("fraud_summary") or state.get("fraud_result", {}).get("summary", {})
    formatted_summary = json.dumps(summary, ensure_ascii=False)

    _prompt = report_prompt.format_prompt(summary=formatted_summary)

    try:
        llm_output = llm.invoke(_prompt.to_string())
        raw_output = llm_output.content if hasattr(llm_output, "content") else str(llm_output)

        print("📝 Report LLM Raw Output:", raw_output[:200], "...")

        # Parse structured output
        parsed = report_parser.parse(raw_output)

    except Exception as e:
        print(f"⚠️ Report parsing failed: {e}")
        parsed = ReportOutput(
            summary_text="Unable to parse LLM response. Using fallback summary.",
            insights="No detailed insights available.",
            recommendations="Retry the request or verify fraud detection pipeline."
        )

    # ✅ Build clean Markdown report (UI-friendly)
    md = f"""
        #  {parsed.title}
        
        **Summary:**  
        {parsed.summary_text or "No summary available."}
        
        **Insights:**  
        {parsed.insights or "No insights generated."}
        
        **Recommendations:**  
        {parsed.recommendations or "No recommendations provided."}
        """

    # Update state
    state["report_markdown"] = md.strip()
    print("report_generator_agent → Markdown ready for UI rendering ✅")

    return state
