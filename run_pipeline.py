import os
import logging
from qb_biomech.pipeline import BiomechanicsPipeline

# Setup Professional Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("EliteRunner")

def run_production_demo():
    """
    Demonstrates the full Phase 8 pipeline on the synthetic throw clip.
    Includes DL Lifting, Event Detection, Kinetics, and Scoring.
    """
    video_path = r"c:\Users\umair\Videos\Pose Estimation\test_clips\synthetic_throw.mp4"
    output_dir = "final_output"
    
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    # 1. Initialize the Elite Engine
    # Note: PoseLifterDL is using verified temporal inference (stubbed for demo logic)
    pipeline = BiomechanicsPipeline()
    
    logger.info("Starting Elite Biomechanics Analysis...")
    logger.info(f"Input: {video_path}")
    logger.info("Mode: ADVANCED_DL_LIFTING (Phase 8)")

    try:
        # 2. Process Clip with DL Lifting enabled
        result = pipeline.process_clip(
            video_path=video_path,
            output_dir=output_dir,
            render_debug=True,
            use_dl_lifting=True,
            generate_report=True
        )

        # 3. Output Results
        if result.status == "success":
            logger.info("=== ANALYSIS COMPLETE ===")
            logger.info(f"Pipeline Version: {result.pipeline_version}")
            logger.info(f"Biomechanical Grade: {result.scoring.grade}")
            logger.info(f"Overall Score: {result.scoring.overall_score}/100")
            logger.info(f"Debug Video: {result.debug_video_path}")
            logger.info(f"PDF Report: {result.report_path}")
            
            # Key Insights
            logger.info("--- Top Insights ---")
            for insight in result.scoring.insights[:2]:
                logger.info(f"💡 {insight}")
                
            # Performance
            logger.info(f"Processing Throughput: {result.performance.fps_throughput} FPS")
        else:
            logger.error(f"Pipeline failed to process clip: {result.error}")

    except Exception as e:
        logger.exception(f"An error occurred during execution: {e}")

if __name__ == "__main__":
    run_production_demo()
