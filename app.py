import os
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any

from agent.core import run_agent_search
from agent.db import _load_db

app = FastAPI(
    title="AI Agent Procurement & Matching System",
    description="An agentic system that extracts constraints, plans, queries databases, ranks matches, verifies, self-corrects, and awaits human approval.",
    version="1.0.0"
)

# Enable CORS for frontend development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global in-memory state for the active agent search session
active_session = {
    "query": None,
    "entity_type": None,
    "constraints": None,
    "plan": None,
    "matches": [],
    "validation_history": [],
    "missing_info_risks": [],
    "outreach_draft": None,
    "validation_status": "Awaiting Run",
    "status": "Idle",  # Idle, Running, Awaiting user approval, Approved, Rejected, Refused
    "error_message": None,
    "awaiting_approval": False
}

class QueryRequest(BaseModel):
    query: str
    force_simulated: Optional[bool] = False

@app.post("/api/query")
async def start_query(req: QueryRequest):
    """
    Triggers the AI agent search pipeline.
    """
    global active_session
    active_session["status"] = "Running"
    active_session["error_message"] = None
    
    try:
        # Run agent loop
        result = run_agent_search(req.query, force_simulated=req.force_simulated)
        
        # Update session state with the agent execution report
        active_session.update(result)
        
        return {"status": "success", "session": active_session}
    except Exception as e:
        active_session["status"] = "Failed"
        active_session["error_message"] = str(e)
        active_session["validation_status"] = "Failed"
        active_session["awaiting_approval"] = False
        raise HTTPException(status_code=500, detail=f"Agent runtime error: {str(e)}")

@app.get("/api/status")
async def get_status():
    """
    Get the status of the active search session.
    """
    return active_session

@app.post("/api/approve")
async def approve_match():
    """
    Human-in-the-loop approval of proposed matches.
    """
    global active_session
    if active_session["status"] != "Awaiting user approval" and not active_session["awaiting_approval"]:
        raise HTTPException(status_code=400, detail="No recommendations are active for approval.")
        
    active_session["status"] = "Approved"
    active_session["awaiting_approval"] = False
    return {"status": "success", "message": "Recommendations approved. Outreach draft ready to send."}

@app.post("/api/reject")
async def reject_match():
    """
    Human-in-the-loop rejection of proposed matches.
    """
    global active_session
    if active_session["status"] != "Awaiting user approval" and not active_session["awaiting_approval"]:
        raise HTTPException(status_code=400, detail="No recommendations are active for rejection.")
        
    active_session["status"] = "Rejected"
    active_session["awaiting_approval"] = False
    return {"status": "success", "message": "Recommendations rejected. Please refine your query."}

@app.get("/api/database")
async def get_raw_database():
    """
    Get the raw local database content.
    """
    try:
        return _load_db()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Create the frontend directory if it does not exist
frontend_dir = os.path.join(os.path.dirname(__file__), "frontend")
os.makedirs(frontend_dir, exist_ok=True)

# Mount the static directory for the single page application
app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")
