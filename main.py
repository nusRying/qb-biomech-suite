from fastapi import FastAPI, UploadFile, File, BackgroundTasks
from qb_biomech.pipeline import BiomechanicsPipeline
from qb_biomech.utils import PipelineResult
from worker import process_video_task
import os
import json
from pathlib import Path

app = FastAPI(title="ThrowSense Elite API")

UPLOAD_DIR = Path("uploads")
OUTPUT_DIR = Path("reports")
UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

SYNC_DIR = Path("synced_sessions")
SYNC_DIR.mkdir(exist_ok=True)

@app.post("/upload")
async def upload_video(file: UploadFile = File(...)):
    file_path = UPLOAD_DIR / file.filename
    with open(file_path, "wb") as buffer:
        buffer.write(await file.read())
    
    # Offload to Celery worker
    task = process_video_task.delay(str(file_path), str(OUTPUT_DIR))
    return {"status": "processing", "task_id": task.id, "file": file.filename}

@app.post("/sync")
async def sync_session(session: dict):
    """Bridge offline mobile session to the cloud ecosystem."""
    session_id = session.get("id")
    file_path = SYNC_DIR / f"{session_id}.json"
    with open(file_path, "w") as f:
        json.dump(session, f)
    return {"status": "synced", "session_id": session_id}

@app.get("/sessions")
async def get_sessions():
    """Retrieve all synced and processed sessions."""
    sessions = []
    # Load synced sessions
    for file in SYNC_DIR.glob("*.json"):
        with open(file, "r") as f:
            sessions.append(json.load(f))
    
    return sorted(sessions, key=lambda x: x.get("timestamp", ""), reverse=True)

@app.get("/health")
def health():
    return {"status": "healthy", "engine": "elite-v8-dl"}
