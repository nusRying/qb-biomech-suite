"""
Dynamic calibration — convert pixel/normalized coords to real-world units
using shoulder-width as a reference "virtual ruler".
"""

import logging
from dataclasses import dataclass
from typing import Optional

import numpy as np

from qb_biomech.config import CalibratorConfig
from qb_biomech.utils import FrameKeypoints, compute_distance, landmark_to_2d

logger = logging.getLogger(__name__)


@dataclass
class CalibrationResult:
    """Calibration metadata to include in output."""
    reference: str              # "shoulder_width"
    measured_median_norm: float  # median shoulder distance in normalized coords
    scale_m_per_norm: float     # meters per normalized unit
    hip_width_ratio: float      # cross-validation: shoulder/hip ratio
    valid: bool                 # True if calibration is reliable
    warning: Optional[str] = None


class DynamicCalibrator:
    """
    Converts normalized coordinates to real-world units (meters)
    using anatomical reference distances.
    """

    # Expected shoulder-to-hip width ratio (anatomical average)
    EXPECTED_SH_RATIO = 1.40  # shoulders ~1.4x hip width

    def __init__(self, config: Optional[CalibratorConfig] = None):
        self.config = config or CalibratorConfig()
        self._calibration: Optional[CalibrationResult] = None

    @property
    def calibration_info(self) -> Optional[CalibrationResult]:
        return self._calibration

    def calibrate_from_sequence(self, keypoints: list[FrameKeypoints]) -> CalibrationResult:
        """Alias for calibrate() used by the main pipeline."""
        return self.calibrate(keypoints)

    def calibrate(self, keypoints: list[FrameKeypoints]) -> CalibrationResult:
        """
        Compute scale factor from shoulder width across stable frames.

        Steps:
        1. Measure L_SHOULDER ↔ R_SHOULDER distance per frame
        2. Keep only frames where both shoulders have visibility > threshold
        3. Take median distance as reference
        4. Scale = reference_m / median_distance
        5. Cross-validate with hip width ratio

        Returns:
            CalibrationResult with scale factor
        """
        shoulder_distances = []
        hip_distances = []

        for frame_kp in keypoints:
            l_sh = frame_kp.get_landmark("LEFT_SHOULDER")
            r_sh = frame_kp.get_landmark("RIGHT_SHOULDER")
            l_hip = frame_kp.get_landmark("LEFT_HIP")
            r_hip = frame_kp.get_landmark("RIGHT_HIP")

            # Only use frames where shoulders are clearly visible
            if (l_sh and r_sh and
                l_sh.visibility >= self.config.min_visibility_for_reference and
                r_sh.visibility >= self.config.min_visibility_for_reference):

                d = compute_distance(landmark_to_2d(l_sh), landmark_to_2d(r_sh))
                if d > 1e-6:
                    shoulder_distances.append(d)

            # Hip distance for cross-validation
            if (l_hip and r_hip and
                l_hip.visibility >= self.config.min_visibility_for_reference and
                r_hip.visibility >= self.config.min_visibility_for_reference):

                d = compute_distance(landmark_to_2d(l_hip), landmark_to_2d(r_hip))
                if d > 1e-6:
                    hip_distances.append(d)

        if not shoulder_distances:
            logger.warning("No frames with visible shoulders — calibration failed")
            self._calibration = CalibrationResult(
                reference="shoulder_width",
                measured_median_norm=0,
                scale_m_per_norm=1.0,
                hip_width_ratio=0,
                valid=False,
                warning="Shoulders not visible in any frame"
            )
            return self._calibration

        median_shoulder = float(np.median(shoulder_distances))
        scale = self.config.reference_shoulder_width_m / median_shoulder

        # Cross-validate with hip width
        warning = None
        hip_ratio = 0.0
        if hip_distances:
            median_hip = float(np.median(hip_distances))
            hip_ratio = median_shoulder / median_hip if median_hip > 1e-6 else 0
            deviation = abs(hip_ratio - self.EXPECTED_SH_RATIO) / self.EXPECTED_SH_RATIO

            if deviation > self.config.hip_shoulder_ratio_tolerance:
                warning = (
                    f"Shoulder/hip ratio ({hip_ratio:.2f}) deviates "
                    f"{deviation*100:.0f}% from expected ({self.EXPECTED_SH_RATIO}). "
                    f"Calibration may be inaccurate."
                )
                logger.warning(warning)

        self._calibration = CalibrationResult(
            reference="shoulder_width",
            measured_median_norm=round(median_shoulder, 6),
            scale_m_per_norm=round(scale, 6),
            hip_width_ratio=round(hip_ratio, 3),
            valid=True,
            warning=warning,
        )

        logger.info(
            f"Calibration: median shoulder = {median_shoulder:.4f} norm units, "
            f"scale = {scale:.4f} m/unit "
            f"({len(shoulder_distances)} frames used)"
        )
        return self._calibration

    def to_meters(self, norm_distance: float) -> float:
        """Convert a normalized distance to meters."""
        if self._calibration is None or not self._calibration.valid:
            return norm_distance
        return norm_distance * self._calibration.scale_m_per_norm

    def velocity_to_ms(self, norm_velocity: float) -> float:
        """Convert a normalized velocity (per second) to m/s."""
        return self.to_meters(norm_velocity)
