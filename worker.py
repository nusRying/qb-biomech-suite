from celery import Celery
import os

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
celery_app = Celery("biomech_worker", broker=REDIS_URL)

@celery_app.task(name="process_video")
def process_video_task(video_path: str, output_dir: str):
    from qb_biomech.pipeline import BiomechanicsPipeline
    pipeline = BiomechanicsPipeline()
    return pipeline.process_clip(video_path, output_dir)
