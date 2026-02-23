from fastapi import FastAPI, UploadFile, File, BackgroundTasks
from qb_biomech.pipeline import BiomechanicsPipeline
from qb_biomech.utils import PipelineResult
from worker import process_video_task
import os
from pathlib import Path

app = FastAPI(title="ThrowSense Elite API")

UPLOAD_DIR = Path("uploads")
OUTPUT_DIR = Path("reports")
UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

@app.post("/upload")
async def upload_video(file: UploadFile = File(...)):
    file_path = UPLOAD_DIR / file.filename
    with open(file_path, "wb") as buffer:
        buffer.write(await file.read())
    
    # Offload to Celery worker
    task = process_video_task.delay(str(file_path), str(OUTPUT_DIR))
    return {"status": "processing", "task_id": task.id, "file": file.filename}

@app.get("/health")
def health():
    return {"status": "healthy", "engine": "elite-v8-dl"}
