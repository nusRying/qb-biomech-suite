"""
Biomechanics metrics — Milestone 1: elbow angle, trunk lean, wrist peak velocity.
All metrics use confidence-weighted landmark visibility.
"""

import logging
from typing import Optional, List, Dict

import numpy as np

from qb_biomech.config import MetricsConfig
from qb_biomech.calibrator import DynamicCalibrator
from qb_biomech.utils import (
    FrameKeypoints, MetricResult,
    compute_angle, angle_to_vertical,
    landmark_to_2d, landmark_to_array,
    compute_velocity, compute_speed,
)
from qb_biomech.event_detector import Event, ThrowState
from qb_biomech.metrics_3d import MetricsEngine3D

logger = logging.getLogger(__name__)


class MetricsEngine:
    """
    Computes biomechanics metrics from smoothed + normalized keypoints.
    Milestone 1: elbow angle at release, trunk lean, wrist peak velocity.
    """

    def __init__(
        self,
        config: Optional[MetricsConfig] = None,
        calibrator: Optional[DynamicCalibrator] = None,
    ):
        self.config = config or MetricsConfig()
        self.calibrator = calibrator
        self.engine_3d = None 

    def compute(
        self,
        keypoints: list[FrameKeypoints],
        fps: float,
        events: Optional[List] = None
    ) -> list[MetricResult]:
        """
        Compute all Milestone 1 metrics.

        Args:
            keypoints: smoothed + normalized keypoints
            fps: video FPS

        Returns:
            List of MetricResult (only metrics above confidence threshold)
        """
        metrics = []
        self.engine_3d = MetricsEngine3D(fps=fps)
        
        release_idx = None
        stride_idx = None
        
        if events:
            for e in events:
                if e.state == ThrowState.BALL_RELEASE:
                    for idx, kp in enumerate(keypoints):
                        if kp.frame == e.frame_idx:
                            release_idx = idx
                if e.state == ThrowState.STRIDE_PLANT:
                    for idx, kp in enumerate(keypoints):
                        if kp.frame == e.frame_idx:
                            stride_idx = idx
        
        if release_idx is None:
            release_idx = self._find_release_frame(keypoints, fps)
            
        if release_idx is not None:
            # Elbow angle
            elbow = self._compute_elbow_angle(keypoints, release_idx)
            if elbow: metrics.append(elbow)
            
            # 3D Metrics
            elbow_av = self.engine_3d.compute_segment_angular_velocity(keypoints, ["RIGHT_SHOULDER", "RIGHT_ELBOW"], "RIGHT")
            if elbow_av:
                metrics.append(elbow_av)
                power = self.engine_3d.compute_joint_power_proxy(elbow_av, "FOREARM")
                if power: metrics.append(power)
                
            xfactor_v = self.engine_3d.compute_xfactor_velocity(keypoints)
            if xfactor_v: metrics.append(xfactor_v)

        # 3. Wrist Peak Velocity (doesn't need exact release frame)
        wrist_vel = self._compute_wrist_peak_velocity(keypoints, fps)
        if wrist_vel:
            metrics.append(wrist_vel)

        logger.info(f"Computed {len(metrics)} metrics")
        return metrics

    # ------------------------------------------------------------------
    # Release frame detection
    # ------------------------------------------------------------------

    def _find_release_frame(
        self, keypoints: list[FrameKeypoints], fps: float
    ) -> Optional[int]:
        """
        Find the release frame using wrist peak velocity.
        Returns index into the keypoints list (not the video frame number).
        """
        if len(keypoints) < 3:
            return None

        # Extract right wrist positions across frames
        positions = []
        for kp in keypoints:
            rw = kp.get_landmark("RIGHT_WRIST")
            if rw and rw.visibility > 0.3:
                positions.append([rw.x, rw.y])
            else:
                positions.append([np.nan, np.nan])

        positions = np.array(positions)

        # Interpolate NaN gaps
        for axis in range(2):
            series = positions[:, axis]
            nans = np.isnan(series)
            if np.all(nans):
                return None
            if np.any(nans):
                series[nans] = np.interp(
                    np.where(nans)[0], np.where(~nans)[0], series[~nans]
                )

        # Compute speed
        vel = compute_velocity(positions, fps)
        speeds = compute_speed(vel)

        # Peak speed = release point
        peak_idx = int(np.argmax(speeds))

        logger.debug(
            f"Release frame detected at keypoint index {peak_idx} "
            f"(video frame {keypoints[peak_idx].frame}), "
            f"speed={speeds[peak_idx]:.4f}"
        )
        return peak_idx

    # ------------------------------------------------------------------
    # Individual metrics
    # ------------------------------------------------------------------

    def _compute_elbow_angle(
        self, keypoints: list[FrameKeypoints], release_idx: int
    ) -> Optional[MetricResult]:
        """Angle at RIGHT_ELBOW formed by SHOULDER→ELBOW→WRIST."""
        kp = keypoints[release_idx]
        shoulder = kp.get_landmark("RIGHT_SHOULDER")
        elbow = kp.get_landmark("RIGHT_ELBOW")
        wrist = kp.get_landmark("RIGHT_WRIST")

        if not all([shoulder, elbow, wrist]):
            return None

        # Multiplicative confidence
        confidence = shoulder.visibility * elbow.visibility * wrist.visibility
        if confidence < self.config.min_confidence_accept:
            logger.debug(f"Elbow angle rejected: confidence {confidence:.3f}")
            return None

        angle = compute_angle(
            landmark_to_array(shoulder),
            landmark_to_array(elbow),
            landmark_to_array(wrist),
        )

        return MetricResult(
            name="elbow_angle_at_release",
            value=round(angle, 1),
            unit="degrees",
            frame=kp.frame,
            timestamp_ms=kp.timestamp_ms,
            confidence=round(confidence, 3),
            reference_range=self.config.elbow_angle_range,
        )

    def _compute_trunk_lean(
        self, keypoints: list[FrameKeypoints], release_idx: int
    ) -> Optional[MetricResult]:
        """Angle of shoulder-hip midline vs vertical at release."""
        kp = keypoints[release_idx]

        l_shoulder = kp.get_landmark("LEFT_SHOULDER")
        r_shoulder = kp.get_landmark("RIGHT_SHOULDER")
        l_hip = kp.get_landmark("LEFT_HIP")
        r_hip = kp.get_landmark("RIGHT_HIP")

        if not all([l_shoulder, r_shoulder, l_hip, r_hip]):
            return None

        confidence = (
            l_shoulder.visibility * r_shoulder.visibility *
            l_hip.visibility * r_hip.visibility
        ) ** 0.25  # geometric mean for 4 landmarks

        if confidence < self.config.min_confidence_accept:
            return None

        # Midpoints
        shoulder_mid = (landmark_to_2d(l_shoulder) + landmark_to_2d(r_shoulder)) / 2
        hip_mid = (landmark_to_2d(l_hip) + landmark_to_2d(r_hip)) / 2

        angle = angle_to_vertical(hip_mid, shoulder_mid)

        return MetricResult(
            name="trunk_lean_at_release",
            value=round(angle, 1),
            unit="degrees",
            frame=kp.frame,
            timestamp_ms=kp.timestamp_ms,
            confidence=round(confidence, 3),
            reference_range=self.config.trunk_lean_range,
        )

    def _compute_wrist_peak_velocity(
        self, keypoints: list[FrameKeypoints], fps: float
    ) -> Optional[MetricResult]:
        """Peak wrist speed from smoothed trajectory."""
        if len(keypoints) < 3:
            return None

        positions = []
        visibilities = []

        for kp in keypoints:
            rw = kp.get_landmark("RIGHT_WRIST")
            if rw and rw.visibility > 0.3:
                positions.append([rw.x, rw.y])
                visibilities.append(rw.visibility)
            else:
                positions.append([np.nan, np.nan])
                visibilities.append(0.0)

        positions = np.array(positions)

        # Interpolate NaN gaps
        for axis in range(2):
            series = positions[:, axis]
            nans = np.isnan(series)
            if np.all(nans):
                return None
            if np.any(nans):
                series[nans] = np.interp(
                    np.where(nans)[0], np.where(~nans)[0], series[~nans]
                )

        vel = compute_velocity(positions, fps)
        speeds = compute_speed(vel)
        peak_idx = int(np.argmax(speeds))
        peak_speed = float(speeds[peak_idx])

        # Convert to m/s if calibrator available
        unit = "norm_units/s"
        if self.calibrator and self.calibrator.calibration_info and self.calibrator.calibration_info.valid:
            peak_speed = self.calibrator.velocity_to_ms(peak_speed)
            unit = "m/s"

        # Confidence from wrist visibility at peak frame
        confidence = visibilities[peak_idx] if peak_idx < len(visibilities) else 0.5

        if confidence < self.config.min_confidence_accept:
            return None

        kp = keypoints[peak_idx]

        return MetricResult(
            name="wrist_peak_velocity",
            value=round(peak_speed, 1),
            unit=unit,
            frame=kp.frame,
            timestamp_ms=kp.timestamp_ms,
            confidence=round(confidence, 3),
            reference_range=self.config.wrist_velocity_range,
        )
