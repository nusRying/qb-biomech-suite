"""
Clip quality checks — validates video quality and pose detection reliability.
Includes depth consistency check (bone-length variance).
"""

import logging
from typing import Optional

import cv2
import numpy as np

from qb_biomech.config import QualityConfig
from qb_biomech.preprocessor import VideoMetadata
from qb_biomech.utils import (
    FrameKeypoints, QualityResult, QualityReport,
    compute_distance, landmark_to_2d,
)

logger = logging.getLogger(__name__)


# Bone pairs for depth consistency: (landmark_a, landmark_b, bone_name)
BONE_PAIRS = [
    ("RIGHT_SHOULDER", "RIGHT_ELBOW", "right_upper_arm"),
    ("RIGHT_ELBOW", "RIGHT_WRIST", "right_forearm"),
    ("LEFT_SHOULDER", "LEFT_ELBOW", "left_upper_arm"),
    ("LEFT_ELBOW", "LEFT_WRIST", "left_forearm"),
    ("RIGHT_HIP", "RIGHT_KNEE", "right_thigh"),
    ("RIGHT_KNEE", "RIGHT_ANKLE", "right_shin"),
    ("LEFT_HIP", "LEFT_KNEE", "left_thigh"),
    ("LEFT_KNEE", "LEFT_ANKLE", "left_shin"),
]


class QualityChecker:
    """
    Validates clip quality from metadata + extracted keypoints.
    Each check produces a QualityResult; aggregate → QualityReport.
    """

    def __init__(self, config: Optional[QualityConfig] = None):
        self.config = config or QualityConfig()

    def run_all(
        self,
        keypoints: list[FrameKeypoints],
        metadata: VideoMetadata,
        calibrator_result: Optional[object] = None,
    ) -> QualityReport:
        """Alias for check_all() used by the main pipeline."""
        return self.check_all(metadata, keypoints)

    def check_all(
        self,
        metadata: VideoMetadata,
        keypoints: list[FrameKeypoints],
        frames: Optional[list[tuple[int, np.ndarray]]] = None,
    ) -> QualityReport:
        """
        Run all quality checks and produce aggregate report.

        Args:
            metadata: video metadata
            keypoints: extracted (smoothed) keypoints
            frames: optional raw frames for blur/lighting checks

        Returns:
            QualityReport with verdict and individual check results
        """
        checks = []

        # Metadata-based checks
        checks.append(self._check_resolution(metadata))
        checks.append(self._check_fps(metadata))
        checks.append(self._check_duration(metadata))

        # Keypoint-based checks
        checks.append(self._check_person_detection(keypoints, metadata.total_frames))
        checks.append(self._check_occlusion(keypoints))
        checks.append(self._check_depth_consistency(keypoints))

        # Frame-based checks (optional — only if raw frames provided)
        if frames:
            checks.append(self._check_blur(frames))
            checks.append(self._check_lighting(frames))

        # Aggregate verdict
        failed = [c for c in checks if not c.passed]
        if any(c.name == "depth_consistency" or c.name == "person_detection"
               for c in failed):
            verdict = "FAIL"
        elif failed:
            verdict = "WARN"
        else:
            verdict = "PASS"

        reasons = [c.reason for c in failed]

        report = QualityReport(verdict=verdict, checks=checks, reasons=reasons)

        logger.info(
            f"Quality: {verdict} — "
            f"{len(checks) - len(failed)}/{len(checks)} checks passed"
        )
        return report

    # ------------------------------------------------------------------
    # Individual checks
    # ------------------------------------------------------------------

    def _check_resolution(self, meta: VideoMetadata) -> QualityResult:
        passed = meta.height >= self.config.min_resolution_height
        return QualityResult(
            name="resolution",
            passed=passed,
            reason="" if passed else (
                f"Resolution too low: {meta.height}p "
                f"(minimum: {self.config.min_resolution_height}p)"
            ),
            score=min(meta.height / self.config.min_resolution_height, 1.0),
        )

    def _check_fps(self, meta: VideoMetadata) -> QualityResult:
        passed = meta.fps >= self.config.min_fps
        return QualityResult(
            name="fps",
            passed=passed,
            reason="" if passed else (
                f"FPS too low: {meta.fps} (minimum: {self.config.min_fps})"
            ),
            score=min(meta.fps / self.config.min_fps, 1.0),
        )

    def _check_duration(self, meta: VideoMetadata) -> QualityResult:
        if meta.duration_s < self.config.min_duration_s:
            return QualityResult(
                name="duration", passed=False,
                reason=f"Video too short: {meta.duration_s}s (min: {self.config.min_duration_s}s)",
                score=0,
            )
        if meta.duration_s > self.config.max_duration_s:
            return QualityResult(
                name="duration", passed=False,
                reason=f"Video too long: {meta.duration_s}s (max: {self.config.max_duration_s}s)",
                score=0,
            )
        return QualityResult(name="duration", passed=True, reason="", score=1.0)

    def _check_person_detection(
        self, keypoints: list[FrameKeypoints], total_frames: int
    ) -> QualityResult:
        """Check that a person was detected in enough frames."""
        if total_frames == 0:
            return QualityResult(
                name="person_detection", passed=False,
                reason="No frames in video", score=0,
            )

        ratio = len(keypoints) / total_frames
        passed = ratio >= self.config.min_person_detection_ratio

        return QualityResult(
            name="person_detection",
            passed=passed,
            reason="" if passed else (
                f"Person detected in only {ratio*100:.0f}% of frames "
                f"(threshold: {self.config.min_person_detection_ratio*100:.0f}%)"
            ),
            score=round(ratio, 3),
        )

    def _check_occlusion(self, keypoints: list[FrameKeypoints]) -> QualityResult:
        """Check average landmark visibility."""
        if not keypoints:
            return QualityResult(
                name="occlusion", passed=False,
                reason="No keypoints to check", score=0,
            )

        avg_vis = np.mean([kp.avg_visibility for kp in keypoints])
        passed = avg_vis >= self.config.min_avg_visibility

        return QualityResult(
            name="occlusion",
            passed=passed,
            reason="" if passed else (
                f"Average landmark visibility too low: {avg_vis:.2f} "
                f"(threshold: {self.config.min_avg_visibility})"
            ),
            score=round(float(avg_vis), 3),
        )

    def _check_depth_consistency(self, keypoints: list[FrameKeypoints]) -> QualityResult:
        """
        Check bone-length consistency across frames.
        If bone lengths vary significantly, camera angle is too oblique
        or severe occlusion is causing landmark drift.
        """
        if len(keypoints) < 5:
            return QualityResult(
                name="depth_consistency", passed=True,
                reason="Too few frames to assess", score=1.0,
            )

        bone_cvs = {}

        for lm_a_name, lm_b_name, bone_name in BONE_PAIRS:
            lengths = []

            for frame_kp in keypoints:
                lm_a = frame_kp.get_landmark(lm_a_name)
                lm_b = frame_kp.get_landmark(lm_b_name)

                if (lm_a and lm_b and
                    lm_a.visibility > 0.5 and lm_b.visibility > 0.5):
                    d = compute_distance(landmark_to_2d(lm_a), landmark_to_2d(lm_b))
                    if d > 1e-6:
                        lengths.append(d)

            if len(lengths) >= 5:
                cv = float(np.std(lengths) / np.mean(lengths))
                bone_cvs[bone_name] = round(cv, 4)

        if not bone_cvs:
            return QualityResult(
                name="depth_consistency", passed=True,
                reason="Insufficient bone data", score=1.0,
            )

        max_cv_bone = max(bone_cvs, key=bone_cvs.get)
        max_cv = bone_cvs[max_cv_bone]
        passed = max_cv <= self.config.max_bone_length_cv

        return QualityResult(
            name="depth_consistency",
            passed=passed,
            reason="" if passed else (
                f"Depth inconsistency: {max_cv_bone} length varies "
                f"{max_cv*100:.0f}% (threshold: {self.config.max_bone_length_cv*100:.0f}%). "
                f"Camera angle too oblique — record from a perpendicular side view."
            ),
            score=round(1.0 - min(max_cv / self.config.max_bone_length_cv, 1.0), 3),
        )

    def _check_blur(self, frames: list[tuple[int, np.ndarray]]) -> QualityResult:
        """Detect blur using Laplacian variance."""
        blur_scores = []
        blurry_count = 0

        for _, frame in frames:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            variance = cv2.Laplacian(gray, cv2.CV_64F).var()
            blur_scores.append(variance)
            if variance < self.config.blur_threshold:
                blurry_count += 1

        blurry_ratio = blurry_count / len(frames) if frames else 0
        avg_score = float(np.mean(blur_scores)) if blur_scores else 0
        passed = blurry_ratio < 0.30  # < 30% frames blurry

        return QualityResult(
            name="blur",
            passed=passed,
            reason="" if passed else (
                f"Excessive blur: {blurry_ratio*100:.0f}% of frames below "
                f"sharpness threshold (avg Laplacian: {avg_score:.0f})"
            ),
            score=round(1.0 - blurry_ratio, 3),
        )

    def _check_lighting(self, frames: list[tuple[int, np.ndarray]]) -> QualityResult:
        """Check lighting via mean pixel intensity."""
        intensities = []

        for _, frame in frames:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            intensities.append(float(gray.mean()))

        avg_intensity = float(np.mean(intensities)) if intensities else 128

        if avg_intensity < self.config.min_lighting_intensity:
            return QualityResult(
                name="lighting", passed=False,
                reason=f"Too dark: avg intensity {avg_intensity:.0f} "
                       f"(minimum: {self.config.min_lighting_intensity})",
                score=round(avg_intensity / 255, 3),
            )

        if avg_intensity > self.config.max_lighting_intensity:
            return QualityResult(
                name="lighting", passed=False,
                reason=f"Too bright/washed out: avg intensity {avg_intensity:.0f} "
                       f"(maximum: {self.config.max_lighting_intensity})",
                score=round(1.0 - (avg_intensity - 220) / 35, 3),
            )

        return QualityResult(
            name="lighting", passed=True, reason="",
            score=round(avg_intensity / 255, 3),
        )
