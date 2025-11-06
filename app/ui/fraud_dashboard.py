import streamlit as st
import requests
import json
from datetime import datetime
import pandas as pd
import time

st.set_page_config(
    page_title="🕵️ Fraud Detection Dashboard",
    page_icon="💰",
    layout="wide"
)

# ---------------------------------------------------------
# Helper — Stream events from FastAPI
# ---------------------------------------------------------
def stream_fraud_detection(query: str, session_id: str):
    url = f"http://127.0.0.1:8000/detect_fraud?query={query}&session_id={session_id}"
    with requests.get(url, stream=True) as r:
        for line in r.iter_lines(decode_unicode=True):
            if line:
                try:
                    event = json.loads(line)
                    yield event
                except json.JSONDecodeError:
                    continue


# ---------------------------------------------------------
# UI — Query Section
# ---------------------------------------------------------
st.title("💰 Real-Time Fraud Detection Dashboard")
st.markdown("Enter a natural language query (e.g. *Find transactions above $1000 and summarize fraud risk*).")

query = st.text_input("Query:", placeholder="Find suspicious transactions over $10,000 in the last month...")
run_button = st.button("🚀 Run Fraud Detection")

if run_button and query:
    session_id = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    progress = st.progress(0)
    status_box = st.empty()
    summary_box = st.container()
    chart_box = st.container()
    report_box = st.container()

    progress_val = 0
    status_box.info("🧠 Initializing fraud detection...")

    for event in stream_fraud_detection(query, session_id):
        status = event.get("status")

        if status == "started":
            status_box.info(event["message"])
            progress_val = 10
            progress.progress(progress_val)

        elif status == "update":
            status_box.success(event["message"])
            progress_val = min(progress_val + 30, 90)
            progress.progress(progress_val)

            fraud_summary = event.get("fraud_summary", {})
            if fraud_summary:
                with summary_box:
                    st.subheader("📊 Live Fraud Summary")
                    cols = st.columns(2)
                    cols[0].metric("Flagged Transactions", fraud_summary.get("total_flagged_transactions", 0))
                    cols[1].metric("Top Users", len(fraud_summary.get("top_flagged_users", [])))
                    st.markdown("---")
                    st.markdown("#### 🔍 Top Categories")
                    df = pd.DataFrame(fraud_summary.get("top_categories", []))
                    if not df.empty:
                        st.bar_chart(df.set_index("category")["count"])
                    else:
                        st.caption("_No suspicious categories detected._")

        elif status == "complete":
            progress.progress(100)
            status_box.success(event["message"])

            final_state = event.get("final_state", {})
            fraud_summary = final_state.get("fraud_summary", {})
            report = final_state.get("report", "")

            with summary_box:
                st.subheader("✅ Final Fraud Summary")
                if fraud_summary:
                    st.metric("Total Flagged", fraud_summary.get("total_flagged_transactions", 0))
                    st.json(fraud_summary)

            with report_box:
                st.subheader("🧾 Detailed Report")
                st.markdown(report, unsafe_allow_html=True)

            break  # stop loop after completion

        elif status == "error":
            progress.empty()
            status_box.error(event["message"])
            break

        time.sleep(0.2)  # smooth UI transition

    st.toast("✅ Fraud detection completed", icon="🎯")

elif run_button and not query:
    st.warning("⚠️ Please enter a valid query to start analysis.")
