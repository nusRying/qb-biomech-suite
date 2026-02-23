"""
Main pipeline orchestrator — ties all modules together.
Implements the full flow: Extract → Smooth → Normalize → Calibrate → Validate → Measure → Render.
"""

import json
import logging
from dataclasses import asdict
from pathlib import Path
from typing import Optional

from qb_biomech.config import PipelineConfig
from qb_biomech.preprocessor import VideoPreprocessor
from qb_biomech.pose_estimator import PoseEstimator
from qb_biomech.temporal_smoother import TemporalSmoother
from qb_biomech.body_normalizer import BodyFrameNormalizer
from qb_biomech.calibrator import DynamicCalibrator
from qb_biomech.quality_checker import QualityChecker
from qb_biomech.action_window_detector import ActionWindowDetector
from qb_biomech.metrics import MetricsEngine
from qb_biomech.debug_renderer import DebugVideoRenderer
from qb_biomech.utils import (
    PipelineResult, PipelineTimer, CameraProfile, PerformanceLog,
)

logger = logging.getLogger(__name__)


class BiomechanicsPipeline:
    """
    Full biomechanics pipeline for Milestone 1.

    Pipeline flow:
    1. Preprocess (validate video)
    2. Pass 1: Detect action window (low-res)
    3. Pass 2: Extract keypoints (high-res, action window only)
    4. Temporal smoothing (One-Euro)
    5. Body-frame normalization
    6. Dynamic calibration (shoulder → meters)
    7. Quality checks (incl. depth consistency)
    8. Compute metrics (confidence-weighted)
    9. Render debug video
    """

    VERSION = "1.0.0"

    def __init__(self, config: Optional[PipelineConfig] = None):
        self.config = config or PipelineConfig()

        self.preprocessor = VideoPreprocessor(self.config.quality)
        self.pose_estimator = PoseEstimator(self.config.pose)
        self.smoother = TemporalSmoother(self.config.smoother)
        self.normalizer = BodyFrameNormalizer()
        self.calibrator = DynamicCalibrator(self.config.calibrator)
        self.quality_checker = QualityChecker(self.config.quality)
        self.action_detector = ActionWindowDetector(self.config.action_window)
        self.metrics_engine = MetricsEngine(self.config.metrics, self.calibrator)
        self.debug_renderer = DebugVideoRenderer()

    def process_clip(
        self,
        video_path: str,
        output_dir: str,
        render_debug: bool = True,
    ) -> PipelineResult:
        """
        Process a single video clip through the full pipeline.

        Args:
            video_path: path to input video
            output_dir: directory for output files
            render_debug: whether to render annotated debug video

        Returns:
            PipelineResult with all data
        """
        timer = PipelineTimer()
        video_name = Path(video_path).stem

        logger.info(f"Processing: {video_path}")

        # ----------------------------------------------------------
        # 0. Preprocess — validate video
        # ----------------------------------------------------------
        try:
            with timer.track("preprocess"):
                prepared = self.preprocessor.validate_and_prepare(video_path)
        except ValueError as e:
            logger.error(f"Preprocessing failed: {e}")
            return PipelineResult(
                status="failed",
                pipeline_version=self.VERSION,
                model_version=self.pose_estimator.model_version,
            )

        meta = prepared.metadata

        # ----------------------------------------------------------
        # 1. PASS 1: Find action window (low-res scan)
        # ----------------------------------------------------------
        with timer.track("action_window"):
            action_window = self.action_detector.detect(
                video_path, meta.fps, meta.total_frames
            )

        # ----------------------------------------------------------
        # 2. PASS 2: Extract keypoints (high-res, action window only)
        # ----------------------------------------------------------
        with timer.track("pose_extraction"):
            raw_keypoints = self.pose_estimator.extract_from_video(
                video_path, meta.fps,
                start_frame=action_window.start_frame,
                end_frame=action_window.end_frame,
            )

        if not raw_keypoints:
            logger.error("No keypoints extracted — person not detected")
            return PipelineResult(
                status="failed",
                pipeline_version=self.VERSION,
                model_version=self.pose_estimator.model_version,
                action_window=action_window,
                performance=timer.results(0),
            )

        # ----------------------------------------------------------
        # 3. Temporal smoothing (BEFORE any metrics)
        # ----------------------------------------------------------
        with timer.track("smoothing"):
            smoothed = self.smoother.smooth(raw_keypoints)

        # ----------------------------------------------------------
        # 4. Body-frame normalization
        # ----------------------------------------------------------
        with timer.track("normalization"):
            normalized = self.normalizer.normalize(smoothed)

        # ----------------------------------------------------------
        # 5. Dynamic calibration
        # ----------------------------------------------------------
        with timer.track("calibration"):
            # Calibrate using the smoothed (pre-normalization) keypoints
            # since normalized coords lose the pixel-scale info
            cal_result = self.calibrator.calibrate(smoothed)

        # ----------------------------------------------------------
        # 6. Quality checks (incl. depth consistency)
        # ----------------------------------------------------------
        with timer.track("quality"):
            quality = self.quality_checker.check_all(
                metadata=meta,
                keypoints=smoothed,  # use smoothed for visibility/depth checks
            )

        if quality.verdict == "FAIL":
            logger.warning(f"Quality check failed: {quality.reasons}")
            return PipelineResult(
                status="failed",
                pipeline_version=self.VERSION,
                model_version=self.pose_estimator.model_version,
                quality=quality,
                action_window=action_window,
                performance=timer.results(len(smoothed)),
                calibration_info=self._cal_to_dict(cal_result),
            )

        # ----------------------------------------------------------
        # 7. Compute metrics (confidence-weighted)
        # ----------------------------------------------------------
        with timer.track("metrics"):
            metrics = self.metrics_engine.compute(normalized, meta.fps)

        # ----------------------------------------------------------
        # 8. Render debug video
        # ----------------------------------------------------------
        debug_video_path = None
        if render_debug:
            output_video = str(Path(output_dir) / f"{video_name}_debug.mp4")
            with timer.track("debug_render"):
                try:
                    debug_video_path = self.debug_renderer.render(
                        video_path=video_path,
                        keypoints=smoothed,  # use smoothed (not normalized) for rendering
                        metrics=metrics,
                        quality=quality,
                        output_path=output_video,
                    )
                except Exception as e:
                    logger.warning(f"Debug video rendering failed: {e}")

        # ----------------------------------------------------------
        # 9. Camera profile (future-proofing)
        # ----------------------------------------------------------
        camera_profile = self._estimate_camera_profile(smoothed)

        # ----------------------------------------------------------
        # Build result
        # ----------------------------------------------------------
        perf = timer.results(len(smoothed))

        result = PipelineResult(
            status="success",
            pipeline_version=self.VERSION,
            model_version=self.pose_estimator.model_version,
            quality=quality,
            keypoints=normalized,
            metrics=metrics,
            debug_video_path=debug_video_path,
            action_window=action_window,
            camera_profile=camera_profile,
            performance=perf,
            calibration_info=self._cal_to_dict(cal_result),
        )

        logger.info(
            f"Pipeline complete: {len(metrics)} metrics, "
            f"{perf.total_ms:.0f}ms total, "
            f"{perf.fps_throughput:.1f} fps throughput"
        )

        return result

    def save_results(self, result: PipelineResult, output_path: str):
        """Save pipeline results to JSON."""
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)

        data = self._result_to_dict(result)

        with open(output_path, "w") as f:
            json.dump(data, f, indent=2, default=str)

        logger.info(f"Results saved to: {output_path}")

    def _result_to_dict(self, result: PipelineResult) -> dict:
        """Convert PipelineResult to a JSON-serializable dict."""
        data = {
            "status": result.status,
            "pipeline_version": result.pipeline_version,
            "model_version": result.model_version,
            "disclaimer": (
                "All rotational and transverse-plane metrics are approximations "
                "derived from monocular pose estimation. Results are not equivalent "
                "to marker-based motion capture systems."
            ),
        }

        if result.action_window:
            data["action_window"] = {
                "start_frame": result.action_window.start_frame,
                "end_frame": result.action_window.end_frame,
                "start_s": result.action_window.start_s,
                "end_s": result.action_window.end_s,
                "confidence": result.action_window.confidence,
            }

        if result.calibration_info:
            data["calibration"] = result.calibration_info

        if result.camera_profile:
            data["camera_profile"] = {
                "type": result.camera_profile.type,
                "angle_estimate": result.camera_profile.angle_estimate,
                "confidence": result.camera_profile.confidence,
                "recommendation": result.camera_profile.recommendation,
            }

        if result.quality:
            data["quality"] = {
                "verdict": result.quality.verdict,
                "reasons": result.quality.reasons,
                "checks": {
                    c.name: {
                        "passed": c.passed,
                        "score": c.score,
                        "reason": c.reason,
                    }
                    for c in result.quality.checks
                },
            }

        if result.metrics:
            data["metrics"] = [
                {
                    "name": m.name,
                    "value": m.value,
                    "unit": m.unit,
                    "frame": m.frame,
                    "timestamp_ms": m.timestamp_ms,
                    "confidence": m.confidence,
                    "reference_range": list(m.reference_range),
                }
                for m in result.metrics
            ]

        if result.keypoints:
            data["keypoints_summary"] = {
                "total_frames": len(result.keypoints),
                "landmarks_per_frame": (
                    len(result.keypoints[0].landmarks) if result.keypoints else 0
                ),
                "avg_visibility": round(
                    sum(kp.avg_visibility for kp in result.keypoints) /
                    len(result.keypoints), 3
                ) if result.keypoints else 0,
            }
            # Full keypoints in separate key (can be large)
            data["keypoints"] = [
                {
                    "frame": kp.frame,
                    "timestamp_ms": kp.timestamp_ms,
                    "avg_visibility": round(kp.avg_visibility, 3),
                    "landmarks": [
                        {
                            "id": lm.id,
                            "name": lm.name,
                            "x": round(lm.x, 5),
                            "y": round(lm.y, 5),
                            "z": round(lm.z, 5),
                            "visibility": round(lm.visibility, 3),
                        }
                        for lm in kp.landmarks
                    ],
                }
                for kp in result.keypoints
            ]

        if result.performance:
            data["performance"] = {
                "timings": {
                    k: round(v, 1) for k, v in result.performance.timings.items()
                },
                "total_ms": round(result.performance.total_ms, 1),
                "frames_processed": result.performance.frames_processed,
                "fps_throughput": result.performance.fps_throughput,
            }

        if result.debug_video_path:
            data["debug_video"] = result.debug_video_path

        return data

    def _estimate_camera_profile(
        self, keypoints: list
    ) -> CameraProfile:
        """Estimate camera angle from landmark positions (basic heuristic)."""
        if not keypoints:
            return CameraProfile()

        # Simple heuristic: if both shoulders are visible and roughly equidistant
        # from center, it's likely a front/rear view. If one is much larger
        # (closer), it's a side view.
        shoulder_width_ratios = []
        for kp in keypoints:
            l_sh = kp.get_landmark("LEFT_SHOULDER")
            r_sh = kp.get_landmark("RIGHT_SHOULDER")
            if l_sh and r_sh and l_sh.visibility > 0.5 and r_sh.visibility > 0.5:
                # Compare z-depths
                z_diff = abs(l_sh.z - r_sh.z)
                x_diff = abs(l_sh.x - r_sh.x)
                if x_diff > 1e-6:
                    shoulder_width_ratios.append(z_diff / x_diff)

        if not shoulder_width_ratios:
            return CameraProfile(angle_estimate="unknown", confidence=0.0)

        import numpy as np
        avg_ratio = float(np.median(shoulder_width_ratios))

        # High z-diff / x-diff ratio → side view
        if avg_ratio > 0.5:
            return CameraProfile(
                angle_estimate="side",
                confidence=min(avg_ratio, 1.0),
            )
        elif avg_ratio < 0.15:
            return CameraProfile(
                angle_estimate="front_or_rear",
                confidence=0.7,
                recommendation="Side view recommended for best metric accuracy",
            )
        else:
            return CameraProfile(
                angle_estimate="oblique",
                confidence=0.5,
                recommendation="Try to record from a perpendicular side angle",
            )

    @staticmethod
    def _cal_to_dict(cal_result) -> dict:
        return {
            "reference": cal_result.reference,
            "measured_median_norm": cal_result.measured_median_norm,
            "scale_m_per_norm": cal_result.scale_m_per_norm,
            "hip_width_ratio": cal_result.hip_width_ratio,
            "valid": cal_result.valid,
            "warning": cal_result.warning,
        }

    def close(self):
        """Release resources."""
        self.pose_estimator.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
