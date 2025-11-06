from langgraph.checkpoint.memory import MemorySaver

from app.agents.nodes.audit_logger_node import audit_logger_agent
from app.agents.nodes.data_analyst_node import data_analyst_agent
from app.agents.nodes.fraud_detection_node import fraud_detection_agent
from app.agents.nodes.fraud_investigator_node import fraud_investigator_agent
from app.agents.nodes.report_generator_node import report_generator_agent

memory = MemorySaver()

from langgraph.graph import StateGraph, END
from app.states.agent_fraud_state import FraudState


graph = StateGraph(FraudState)

graph.add_node("analyst", data_analyst_agent)
graph.add_node("fraud_detection", fraud_detection_agent)
graph.add_node("investigator", fraud_investigator_agent)
graph.add_node("report", report_generator_agent)
graph.add_node("audit", audit_logger_agent)

graph.add_edge("analyst", "fraud_detection")
graph.add_edge("fraud_detection", "investigator")
graph.add_edge("investigator", "report")
graph.add_edge("report", "audit")
graph.add_edge("audit", END)

graph.set_entry_point("analyst")

pipeline = graph.compile(checkpointer=memory)


# --- Example run function ---
def run_pipeline(user_prompt: str, session_id: str = "fraud_session_1"):
    """
    Run pipeline and persist state under thread_id=session_id.
    Returns final state dict.
    """
    initial_state: FraudState = {"user_input": user_prompt, "session_id": session_id}
    final_state = pipeline.invoke(initial_state, config={"thread_id": session_id})
    return final_state


# Quick CLI run when invoked directly
if __name__ == "__main__":
    out = run_pipeline("Find transactions above 10000 and summarize fraud risk of last month", session_id="demo_session")
    print("\n--- Final Report Markdown ---\n")
    print(out.get("report_markdown"))
    print("\n--- Audit log path ---")
    print(out.get("audit_log_path"))
