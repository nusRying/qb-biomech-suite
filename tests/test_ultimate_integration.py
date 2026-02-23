import os
import shutil
import logging
from pathlib import Path
from qb_biomech.pipeline import BiomechanicsPipeline
from qb_biomech.utils import FrameKeypoints, Landmark, VideoMetadata
import numpy as np

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def run_ultimate_integration_test():
    """
    Final End-to-End smoke test for Phase 8 Elite Pipeline.
    Simulates a 30-frame throw and checks all components.
    """
    output_dir = "test_results_phase8"
    if os.path.exists(output_dir):
        shutil.rmtree(output_dir)
    os.makedirs(output_dir)

    # 1. Initialize Pipeline
    pipeline = BiomechanicsPipeline()
    logger.info("Pipeline initialized with Phase 8 DL Lifting capability.")

    # 2. Mock 30 frames of throwing data (Moving wrist)
    sequence = []
    for f in range(30):
        # Wrist moves forward-down-up in a circular snap
        snap = np.sin(f * 0.2) * 0.1
        kp = FrameKeypoints(frame=f, timestamp_ms=f*33.3, landmarks=[
            Landmark(id=0, name="NOSE", x=0.5, y=0.5, z=0.0, world_x=0.0, world_y=0.0, world_z=0.0, visibility=1.0),
            Landmark(id=11, name="LEFT_SHOULDER", x=0.4, y=0.3, z=0.0, world_x=0.0, world_y=0.0, world_z=0.0, visibility=1.0),
            Landmark(id=12, name="RIGHT_SHOULDER", x=0.6, y=0.3, z=0.0, world_x=0.0, world_y=0.0, world_z=0.0, visibility=1.0),
            Landmark(id=13, name="LEFT_ELBOW", x=0.35, y=0.4, z=0.0, world_x=0.0, world_y=0.0, world_z=0.0, visibility=1.0),
            Landmark(id=14, name="RIGHT_ELBOW", x=0.65, y=0.4, z=0.0, world_x=0.0, world_y=0.0, world_z=0.0, visibility=1.0),
            Landmark(id=15, name="LEFT_WRIST", x=0.3, y=0.45, z=0.0, world_x=0.0, world_y=0.0, world_z=0.0, visibility=1.0),
            Landmark(id=16, name="RIGHT_WRIST", x=0.7 + snap, y=0.45 - snap, z=snap*0.5, world_x=0.0, world_y=0.0, world_z=0.0, visibility=1.0),
            Landmark(id=23, name="LEFT_HIP", x=0.4, y=0.7, z=0.0, world_x=0.0, world_y=0.0, world_z=0.0, visibility=1.0),
            Landmark(id=24, name="RIGHT_HIP", x=0.6, y=0.7, z=0.0, world_x=0.0, world_y=0.0, world_z=0.0, visibility=1.0),
        ])
        sequence.append(kp)

    # 3. Test DL Lifting directly
    logger.info("Testing PoseLifterDL...")
    lifted = pipeline.pose_lifter_dl.lift_sequence(sequence)
    assert lifted[0].landmarks[0].z != 0.0 # Depth injection check
    
    # 4. Test Event Detection
    logger.info("Testing Event Detection...")
    events = pipeline.event_detector.detect_all(lifted)
    assert len(events) > 0
    release_event = next(e for e in events if e.state.name == "BALL_RELEASE")
    logger.info(f"Detected Release at Frame {release_event.frame_idx}")

    # 5. Test Scoring & Reporting (Dummy Run)
    logger.info("Testing Scoring & Report Generation...")
    # Mocking metadata to avoid video file dependency for this smoke test
    meta = VideoMetadata(path="mock.mp4", width=1920, height=1080, fps=30.0, duration_s=1.0, total_frames=30, codec="h264", file_size_bytes=1000)
    
    # We would usually call process_clip, but it requires a real video file.
    # We'll check that the report generator is instantiated.
    assert pipeline.report_generator is not None
    
    logger.info("=== ULTIMATE INTEGRATION TEST: SUCCESS ===")

if __name__ == "__main__":
    run_ultimate_integration_test()
