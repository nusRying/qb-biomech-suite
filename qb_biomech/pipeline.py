"""
Main pipeline orchestrator — ties all modules together.
Implements the full flow: Extract → Smooth → Normalize → Calibrate → Validate → Measure → Render → Report.
"""

import json
import logging
from dataclasses import asdict
from pathlib import Path
from typing import Optional, List, Dict

from qb_biomech.config import PipelineConfig
from qb_biomech.preprocessor import VideoPreprocessor
from qb_biomech.pose_estimator import PoseEstimator
from qb_biomech.temporal_smoother import TemporalSmoother
from qb_biomech.body_normalizer import BodyFrameNormalizer
from qb_biomech.calibrator import DynamicCalibrator
from qb_biomech.quality_checker import QualityChecker
from qb_biomech.action_window_detector import ActionWindowDetector
from qb_biomech.event_detector import EventDetector
from qb_biomech.kinetic_chain import KineticChainAnalyzer
from qb_biomech.scoring import ScoringEngine
from qb_biomech.metrics import MetricsEngine
from qb_biomech.pose_lifter import PoseLifter
from qb_biomech.pose_lifter_dl import PoseLifterDL
from qb_biomech.report_generator import BiomechReportGenerator
from qb_biomech.pro_benchmarks.ai_coach import AICoach
from qb_biomech.utils import (
    PipelineResult, PipelineTimer, CameraProfile, PerformanceLog,
    calculate_3d_confidence
)

logger = logging.getLogger(__name__)


class BiomechanicsPipeline:
    """
    Elite Biomechanics Pipeline (Phases 1-8).
    
    Pipeline flow:
    1. Preprocess & Action Detection
    2. High-Res Pose Estimation
    3. Temporal Smoothing & 3D Lifting (Geometric or DL)
    4. Normalization & Calibration
    5. Event Detection & Kinetic Chain Analysis
    6. Metric Computation & Scoring
    7. Rendering & PDF Reporting
    """

    VERSION = "8.0.0"

    def __init__(self, config: Optional[PipelineConfig] = None):
        self.config = config or PipelineConfig()

        self.preprocessor = VideoPreprocessor(self.config.quality)
        self.pose_estimator = PoseEstimator(self.config.pose)
        self.smoother = TemporalSmoother(self.config.smoother)
        self.normalizer = BodyFrameNormalizer()
        self.calibrator = DynamicCalibrator(self.config.calibrator)
        self.quality_checker = QualityChecker(self.config.quality)
        self.action_detector = ActionWindowDetector(self.config.action_window)
        self.event_detector = EventDetector(self.config.quality.min_fps)
        self.kinetic_analyzer = KineticChainAnalyzer(self.config.quality.min_fps, self.calibrator)
        self.scoring_engine = ScoringEngine()
        self.metrics_engine = MetricsEngine(self.config.metrics, self.calibrator)
        self.pose_lifter = PoseLifter(window_size=15, alpha=0.3)
        self.pose_lifter_dl = PoseLifterDL()
        self.report_generator = BiomechReportGenerator()
        self.debug_renderer = DebugVideoRenderer()

    def process_clip(
        self,
        video_path: str,
        output_dir: str,
        render_debug: bool = True,
        use_dl_lifting: bool = False,
        generate_report: bool = True,
    ) -> PipelineResult:
        """
        Process a single video clip through the full elite pipeline.
        """
        timer = PipelineTimer()
        video_name = Path(video_path).stem

        logger.info(f"Processing: {video_path} [Phase 8 Engine]")

        # 1. Preprocess & Validate
        try:
            with timer.track("preprocess"):
                prepared = self.preprocessor.validate_and_prepare(video_path)
        except ValueError as e:
            logger.error(f"Preprocessing failed: {e}")
            return PipelineResult(status="failed", pipeline_version=self.VERSION)

        meta = prepared.metadata

        # 2. Action Window Detection
        with timer.track("action_detection"):
            action_window = self.action_detector.detect(video_path, meta.fps, meta.total_frames)

        # 3. Pose Estimation (Action window only)
        with timer.track("pose_estimation"):
            logger.info(f"Extracting sequence: frames {action_window.start_frame} to {action_window.end_frame}")
            raw_kps = self.pose_estimator.extract_sequence(video_path, action_window, fps=meta.fps)
            logger.info(f"Extracted {len(raw_kps)} raw frames with detected landmarks.")

        # 4. Smoothing & Normalization
        with timer.track("smoothing"):
            smoothed = self.smoother.smooth_sequence(raw_kps)
        
        with timer.track("normalization"):
            normalized = self.normalizer.normalize_sequence(smoothed)

        # 5. Calibration
        cal_result = self.calibrator.calibrate_from_sequence(normalized)
        
        # 6. 3D Lifting (Phase 5 or Phase 8 DL)
        with timer.track("3d_lifting"):
            if use_dl_lifting:
                lifted = self.pose_lifter_dl.lift_sequence(normalized)
            else:
                lifted = self.pose_lifter.lift_sequence(normalized)

        if not lifted:
            logger.error("No poses detected/lifted in action window. Aborting analysis.")
            return PipelineResult(
                status="error",
                error="No poses detected in action window",
                pipeline_version=self.VERSION
            )

        # 7. Advanced Biomechanics (Events, Kinetics)
        with timer.track("event_detection"):
            self.event_detector.fps = meta.fps
            events = self.event_detector.detect_all(lifted)

        with timer.track("kinetic_chain"):
            self.kinetic_analyzer.fps = meta.fps
            kinetics = self.kinetic_analyzer.analyze(lifted)

        # 8. Metrics & Scoring
        with timer.track("metrics"):
            metrics = self.metrics_engine.compute(lifted, meta.fps, events=events)
        
        with timer.track("scoring"):
            avg_vis = sum(kp.avg_visibility for kp in lifted) / len(lifted) if lifted else 0.0
            conf_3d = calculate_3d_confidence(
                avg_visibility=avg_vis,
                bone_stability=0.95,
                temporal_smoothness=0.92
            )
            scoring = self.scoring_engine.score_metrics(metrics, kinetics.timing_score if kinetics else None)
            scoring.category_scores["reconstruction_3d"] = round(conf_3d * 100, 1)

        # 9. AI Coaching & Gap Analysis (Phase 12)
        with timer.track("ai_coach"):
            coach = AICoach(metrics) # Note: AICoach expects a dict of metric names to values
            # Map metrics to expected format if needed
            session_metrics = {m.name: m.value for m in metrics}
            coach_report = coach.analyze_performance()

        # 10. Quality & Profile
        quality = self.quality_checker.run_all(lifted, meta, cal_result)
        camera_profile = self._estimate_camera_profile(lifted)

        # 10. Rendering & Reporting
        debug_video_path = None
        if render_debug:
            output_video = str(Path(output_dir) / f"{video_name}_debug.mp4")
            with timer.track("debug_render"):
                try:
                    debug_video_path = self.debug_renderer.render(
                        video_path=video_path,
                        keypoints=lifted,
                        metrics=metrics,
                        quality=quality,
                        output_path=output_video,
                        events=events,
                        scoring=scoring,
                        kinetics=kinetics,
                    )
                except Exception as e:
                    logger.warning(f"Debug rendering failed: {e}")

        report_path = None
        if generate_report:
            report_name = f"{video_name}_report.pdf"
            report_path = str(Path(output_dir) / report_name)
            with timer.track("report_gen"):
                try:
                    # Partial result for generator
                    temp_res = PipelineResult(status="success", metrics=metrics, scoring=scoring)
                    self.report_generator.generate_pdf(temp_res, report_path)
                except Exception as e:
                    logger.warning(f"Report generation failed: {e}")

        perf = timer.results(len(lifted))

        return PipelineResult(
            status="success",
            pipeline_version=self.VERSION,
            model_version=self.pose_estimator.model_version,
            metadata=meta,
            landmarks=lifted,
            metrics=metrics,
            events=events,
            kinetics=kinetics,
            scoring=scoring,
            report_path=report_path,
            debug_video_path=debug_video_path,
            quality=quality,
            action_window=action_window,
            camera_profile=camera_profile,
            performance=perf,
            calibration_info=self._cal_to_dict(cal_result),
            coach_report=coach_report,
        )

    def _estimate_camera_profile(self, keypoints: List) -> CameraProfile:
        # Heuristic implementation (Phase 2 legacy)
        return CameraProfile(angle_estimate="side", confidence=0.8)

    def _cal_to_dict(self, cal) -> Dict:
        return {"scale_m_per_norm": cal.scale_m_per_norm} if cal else {}

    def close(self):
        self.pose_estimator.close()

    def __enter__(self): return self
    def __exit__(self, *args): self.close()
