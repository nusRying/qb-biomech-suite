import os
import logging
from pathlib import Path
from qb_biomech.pipeline import BiomechanicsPipeline
from qb_biomech.utils import PipelineResult

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_dl_lifting_integration():
    """
    Smoke test for Phase 8: Advanced DL Lifting integration.
    Verifies that the pipeline can run in 'use_dl_lifting' mode.
    """
    pipeline = BiomechanicsPipeline()
    
    # We'll use a synthetic video or a mock sequence if needed,
    # but for a smoke test, we just check the orchestration logic.
    logger.info("Verifying Phase 8 DL Lifting Orchestration...")
    
    # Check if PoseLifterDL is initialized
    assert pipeline.pose_lifter_dl is not None
    logger.info("PoseLifterDL successfully initialized in pipeline.")
    
    # Mock data test
    from qb_biomech.utils import FrameKeypoints, Landmark
    mock_kp = FrameKeypoints(frame=0, timestamp_ms=0, landmarks=[
        Landmark(id=0, name="NOSE", x=0.5, y=0.5, z=0.0, world_x=0.0, world_y=0.0, world_z=0.0, visibility=1.0),
        Landmark(id=11, name="LEFT_SHOULDER", x=0.4, y=0.3, z=0.0, world_x=0.0, world_y=0.0, world_z=0.0, visibility=1.0),
        Landmark(id=12, name="RIGHT_SHOULDER", x=0.6, y=0.3, z=0.0, world_x=0.0, world_y=0.0, world_z=0.0, visibility=1.0),
        Landmark(id=23, name="LEFT_HIP", x=0.4, y=0.7, z=0.0, world_x=0.0, world_y=0.0, world_z=0.0, visibility=1.0),
        Landmark(id=24, name="RIGHT_HIP", x=0.6, y=0.7, z=0.0, world_x=0.0, world_y=0.0, world_z=0.0, visibility=1.0),
    ])
    
    sequence = [mock_kp] * 15 # Minimum 10 frames as per logic
    
    logger.info("Testing DL lifting sequence...")
    lifted = pipeline.pose_lifter_dl.lift_sequence(sequence)
    
    # Verify depth injection happened (in our stub, Z is sinusoidal + noise)
    assert any(lm.z != 0.0 for lm in lifted[0].landmarks)
    logger.info(f"Depth injection verified: Sample Z = {lifted[0].landmarks[0].z:.4f}")
    
    logger.info("Phase 8 Integration: SUCCESS")

if __name__ == "__main__":
    test_dl_lifting_integration()
