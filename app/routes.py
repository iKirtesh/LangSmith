import os
from typing import Dict, Any, List
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.config import load_all_config, update_config
from app.tracing import run_research_agent, run_evaluation_flow, get_langsmith_client

router = APIRouter()

# Local storage for fallback/recent runs if LangSmith client is not active
LOCAL_RUNS_CACHE = []

# --- Pydantic Schemas ---
class ConfigUpdateSchema(BaseModel):
    LANGCHAIN_TRACING_V2: str
    LANGCHAIN_ENDPOINT: str
    LANGCHAIN_API_KEY: str
    LANGCHAIN_PROJECT: str
    GOOGLE_API_KEY: str
    OPENAI_API_KEY: str

class AgentRunSchema(BaseModel):
    topic: str

class TestSegmentSchema(BaseModel):
    input: str
    reference: str

class EvaluationSchema(BaseModel):
    dataset_name: str
    test_cases: List[TestSegmentSchema]

# --- Helper to mask keys ---
def mask_key(val: str) -> str:
    if not val:
        return ""
    if len(val) <= 10:
        return "****"
    return f"{val[:8]}...{val[-4:]}"

# --- Routes ---

@router.get("/config")
def get_config():
    """Retrieve environment configurations with masked keys for security."""
    cfg = load_all_config()
    return {
        "LANGCHAIN_TRACING_V2": cfg.get("LANGCHAIN_TRACING_V2", "false"),
        "LANGCHAIN_ENDPOINT": cfg.get("LANGCHAIN_ENDPOINT", "https://api.smith.langchain.com"),
        "LANGCHAIN_PROJECT": cfg.get("LANGCHAIN_PROJECT", "langsmith-showcase"),
        "LANGCHAIN_API_KEY": mask_key(cfg.get("LANGCHAIN_API_KEY", "")),
        "GOOGLE_API_KEY": mask_key(cfg.get("GOOGLE_API_KEY", "")),
        "OPENAI_API_KEY": mask_key(cfg.get("OPENAI_API_KEY", "")),
        # Boolean to check if actually configured (not empty)
        "has_langsmith_key": bool(cfg.get("LANGCHAIN_API_KEY")),
        "has_gemini_key": bool(cfg.get("GOOGLE_API_KEY"))
    }

@router.post("/config")
def save_config(updates: ConfigUpdateSchema):
    """Save new credentials into the local .env configuration."""
    cfg = load_all_config()
    new_data = updates.model_dump()
    
    # Preserve original keys if they are passed as masked placeholders (e.g. contain '...')
    final_updates = {}
    for key, val in new_data.items():
        if "..." in val and cfg.get(key):
            # The user didn't modify this key (it remained masked), so keep original
            final_updates[key] = cfg[key]
        else:
            final_updates[key] = val

    updated = update_config(final_updates)
    return {
        "success": True,
        "message": "Configuration updated successfully.",
        "config": {
            "LANGCHAIN_TRACING_V2": updated.get("LANGCHAIN_TRACING_V2"),
            "LANGCHAIN_ENDPOINT": updated.get("LANGCHAIN_ENDPOINT"),
            "LANGCHAIN_PROJECT": updated.get("LANGCHAIN_PROJECT"),
            "LANGCHAIN_API_KEY": mask_key(updated.get("LANGCHAIN_API_KEY", "")),
            "GOOGLE_API_KEY": mask_key(updated.get("GOOGLE_API_KEY", "")),
            "OPENAI_API_KEY": mask_key(updated.get("OPENAI_API_KEY", ""))
        }
    }

@router.post("/run-agent")
def trigger_agent(payload: AgentRunSchema):
    """Executes the traceable research & summarize nested chain."""
    topic = payload.topic.strip()
    if not topic:
        raise HTTPException(status_code=400, detail="Topic cannot be empty.")
    
    try:
        result = run_research_agent(topic)
        
        # Save to local cache
        LOCAL_RUNS_CACHE.insert(0, {
            "name": "Research & Summarize Agent",
            "topic": topic,
            "summary": result.get("summary"),
            "run_id": result.get("run_id"),
            "trace_url": result.get("trace_url"),
            "execution_time_seconds": result.get("execution_time_seconds"),
            "status": "success",
            "timestamp": "Just Now"
        })
        
        return {
            "success": True,
            "result": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/recent-runs")
def get_recent_runs():
    """Queries actual recent runs from the LangSmith console, falls back to local memory runs."""
    client = get_langsmith_client()
    project = os.environ.get("LANGCHAIN_PROJECT", "langsmith-showcase")
    
    runs = []
    if client:
        try:
            # Query top 10 runs in this project
            project_runs = client.list_runs(project_name=project, limit=10)
            for r in project_runs:
                # Calculate elapsed time in seconds
                elapsed = None
                if r.end_time and r.start_time:
                    elapsed = round((r.end_time - r.start_time).total_seconds(), 2)
                
                # Fetch query or topic from inputs if present
                topic = r.inputs.get("topic") or r.inputs.get("input") or ""
                
                runs.append({
                    "run_id": str(r.id),
                    "name": r.name,
                    "run_type": r.run_type,
                    "topic": topic,
                    "status": r.status or "completed",
                    "execution_time_seconds": elapsed,
                    "trace_url": client.url_of_run(r.id),
                    "timestamp": r.start_time.strftime("%b %d, %H:%M:%S") if r.start_time else "Unknown"
                })
            return {"source": "langsmith", "runs": runs}
        except Exception as e:
            print(f"Failed to fetch runs from LangSmith: {e}")
            # Fall back to local runs cache
            
    # Local cache fallback
    return {"source": "local_cache", "runs": LOCAL_RUNS_CACHE[:10]}

@router.post("/run-evaluation")
def trigger_evaluation(payload: EvaluationSchema):
    """Triggers an offline or live LangSmith evaluation dataset flow."""
    dataset_name = payload.dataset_name.strip()
    if not dataset_name:
         raise HTTPException(status_code=400, detail="Dataset name cannot be empty.")
         
    # Transform schemas to dictionaries
    test_cases_dicts = [case.model_dump() for case in payload.test_cases]
    if not test_cases_dicts:
        # Default fallback test cases if empty
        test_cases_dicts = [
            {"input": "What is the capital of France?", "reference": "Paris"},
            {"input": "Name the fastest land animal.", "reference": "Cheetah"},
            {"input": "What is the primary gas in Earth's atmosphere?", "reference": "Nitrogen"}
        ]
        
    result = run_evaluation_flow(dataset_name, test_cases_dicts)
    return result
