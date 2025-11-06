# 🕵️ Finance Fraud Detection Pipeline

A multi-agent, **LLM-powered fraud detection system for financial transactions.**
This pipeline extracts insights from a finance database, detects suspicious activity, generates reports, 
and maintains an audit log — all orchestrated with LangGraph.

<img width="1536" height="1024" alt="ChatGPT Image Nov 6, 2025, 06_18_55 PM" src="https://github.com/user-attachments/assets/3a95ec69-8b8a-4b8d-91b5-d4aa6e9ee8d5" />

# 🔹 Features

1. ✅ **SQL Data Extraction:** Automatically validates and retrieves transaction data from a finance database.

2. ✅ **Rule-Based & AI Fraud Detection:** Detect high-value and suspicious transactions using combined logic.

3. ✅ **Automated Investigation:** Summarizes findings, assigns risk levels, and suggests next steps.

4. ✅ **Report Generation:** Generates Markdown reports with insights and recommendations.

5. ✅ **Audit Logging:** Saves every pipeline run for compliance and analysis.

6. ✅ **Stateful Orchestration:** LangGraph coordinates multiple agents and persists memory across sessions.

# Architecture Overview
```text
flowchart TD
    A[User Input / Query] --> B[Data Analyst Agent]
    B --> C[Fraud Detection Agent]
    C --> D[Fraud Investigator Agent]
    D --> E[Report Generator Agent]
    E --> F[Audit Logger Agent]
    F --> G[End / Persisted State]
```
<img width="1722" height="606" alt="Screenshot 2025-11-06 at 6 22 15 PM" src="https://github.com/user-attachments/assets/c7695719-4aaf-43ff-974f-862554185286" />

<img width="1667" height="654" alt="Screenshot 2025-11-06 at 6 22 28 PM" src="https://github.com/user-attachments/assets/ad711630-294e-4e6d-a2f6-b24a31f7521c" />


1. **Data Analyst Agent:** Validates SQL, extracts structured data.

2. **Fraud Detection Agent:** Uses LLM + rules to identify suspicious transactions.

3. **Investigator Agent:** Summarizes findings and assigns risk levels.

4. **Report Generator Agent:** Converts results into a professional Markdown report.

5. **Audit Logger Agent:** Saves state to logs/ directory for tracking and compliance.


# Database Integration

* SQLite / Finance DB: Transactions, accounts, users, merchants, portfolios, holdings, budgets, and fraud labels.

* Sample schema includes:

  * transactions(transaction_id, user_id, amount, category, description, ...)

  * accounts(account_id, user_id, balance, account_type, ...)

  * fraud_labels(fraud_id, transaction_id, label, reason)

The system supports querying 6 months of financial data to detect high-value transactions or unusual patterns.

# ⚡ Quick Start
**1. Clone the repository**
```text
git clone https://github.com/yourusername/finance-fraud-pipeline.git
cd finance-fraud-pipeline
```

**2. Install dependencies**
```text
pip install -r requirements.txt
```
**3. Configure environment**

Set your LLM API keys in app/config.py (e.g., OpenAI API key). Ensure your SQLite database path is correct.

**4. Run the pipeline**
```text
from app.pipeline import run_pipeline

user_query = "Find transactions above $1000 and summarize fraud risk"
result = run_pipeline(user_query)
print(result["report_markdown"])
```
# Logs & Reports

**Reports are generated in Markdown format.**

Audit logs are stored in logs/ with timestamps for each session.
```text
logs/
├─ fraud_audit_20251106_175321.json
├─ fraud_audit_20251106_175338.json
└─ ...
```
# 🧩 Extensibility

* Add more agents (e.g., visualization, anomaly detection).

* Adjust rule-based thresholds or add custom categories for fraud detection.

* Plug in additional database sources.
<img width="1586" height="859" alt="Screenshot 2025-11-06 at 6 22 36 PM" src="https://github.com/user-attachments/assets/96259cd8-91ab-4581-a0af-3fceef5e8d06" />

  <img width="1642" height="615" alt="Screenshot 2025-11-06 at 6 22 44 PM" src="https://github.com/user-attachments/assets/3908e78a-c65f-4e62-88bd-1f05913782c3" />


# 🛠️ Tech Stack

* Python 3.11

* LangGraph for orchestrating multi-agent workflows

* Pandas / SQLite for data handling

* Pydantic for structured outputs

* LLM (OpenAI / configurable) for natural language reasoning

* Mermaid / Markdown for visual reporting

# 📄 License

This project is licensed under the MIT License — see LICENSE
 for details.
 
  
