import json

from fastapi import FastAPI
from starlette.responses import StreamingResponse

from app.agents.fraud_detector_agent import run_pipeline



app = FastAPI(title="Fraud Detection API", version="1.0")


@app.get("/")
async def root():
    return {"message": "Fraud Detection API is running!"}


@app.get("/detect_fraud")
async def detect_fraud(query: str, session_id: str = "demo_session"):
    async def fraud_event_stream():
        yield json.dumps({"status": "started", "message": "🧠 Fraud detection started..."}) + "\n"

        try:
            # Run your pipeline synchronously here
            final_state = run_pipeline(query, session_id=session_id)

            # Stream partial updates
            if final_state.get("fraud_result"):
                yield json.dumps({
                    "status": "update",
                    "fraud_summary": final_state["fraud_result"].get("summary", {}),
                    "message": "✅ Fraud summary generated."
                }) + "\n"

            yield json.dumps({
                "status": "complete",
                "message": "✅ Detection completed successfully.",
                "final_state": {
                    "fraud_summary": final_state.get("fraud_summary", {}),
                    "report": final_state.get("report_markdown", "")
                }
            }) + "\n"

        except Exception as e:
            yield json.dumps({"status": "error", "message": f"❌ {str(e)}"}) + "\n"

    return StreamingResponse(fraud_event_stream(), media_type="text/event-stream")