import os
import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from app.config import load_all_config
from app.routes import router as api_router

# Load credentials and environment settings immediately on startup
load_all_config()

app = FastAPI(
    title="LangSmith Tracing & Evaluation Showcase",
    description="Interactive playground showcasing LangSmith LLM tracing, hierarchical agent chains, and automated dataset evaluations.",
    version="1.0.0"
)

# Enable CORS for easy accessibility
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API endpoints
app.include_router(api_router, prefix="/api")

# Get path to static web assets
static_dir = os.path.join(os.path.dirname(__file__), "static")
if not os.path.exists(static_dir):
    os.makedirs(static_dir, exist_ok=True)

# Mount frontend files at the root level
app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")

def main():
    print("\n" + "="*80)
    print("[ACTIVE] LANGSMITH TRACING & EVALUATION SHOWCASE ACTIVE")
    print("[URL] http://127.0.0.1:8000")
    print("="*80 + "\n")
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)

if __name__ == "__main__":
    main()
