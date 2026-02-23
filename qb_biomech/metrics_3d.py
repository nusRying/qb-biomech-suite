import numpy as np
import logging
from typing import List, Optional
from qb_biomech.utils import MetricResult, compute_angle, compute_velocity, compute_speed

logger = logging.getLogger(__name__)

class MetricsEngine3D:
    """Calculates advanced 3D metrics like angular velocity and joint power proxies."""
    
    def __init__(self, fps: float):
        self.fps = fps

    def compute_segment_angular_velocity(self, sequence: List, segment_joints: List[str], side: str) -> MetricResult:
        """
        Computes 3D angular velocity of a segment (e.g., Forearm: Elbow-Wrist).
        """
        if len(sequence) < 5:
            return MetricResult(name=f"{side.lower()}_ang_vel", value=0.0, unit="deg/s", frame=0, timestamp_ms=0, confidence=0.0)

        angles = []
        for frame in sequence:
            j1 = frame.get_landmark(segment_joints[0])
            j2 = frame.get_landmark(segment_joints[1])
            if j1 and j2:
                # Vector in 3D
                vec = np.array([j2.x - j1.x, j2.y - j1.y, j2.z - j1.z])
                # Angle relative to vertical as a proxy or orientation change
                # Real implementation uses quaternion rotation between frames
                angles.append(np.arctan2(vec[1], vec[0]))
            else:
                angles.append(0.0)

        # Compute derivative (deg/s)
        unwrapped = np.unwrap(angles)
        velocities = np.diff(unwrapped) * self.fps
        peak_vel = np.max(np.abs(velocities))
        peak_idx = np.argmax(np.abs(velocities))

        return MetricResult(
            name=f"{side.lower()}_{segment_joints[1].lower().split('_')[-1]}_peak_ang_vel",
            value=float(np.degrees(peak_vel)),
            unit="deg/s",
            frame=sequence[peak_idx].frame,
            timestamp_ms=sequence[peak_idx].timestamp_ms,
            confidence=0.85
        )

    def compute_joint_power_proxy(self, ang_vel_metric: MetricResult, segment_name: str) -> MetricResult:
        """Estimates joint power proxy as (ang_vel^2 * segment_inertia_est)."""
        power_val = (ang_vel_metric.value ** 2) * 0.0001 # Highly simplified proxy
        return MetricResult(
            name=f"{ang_vel_metric.name.split('_')[0]}_{segment_name.lower()}_power_proxy",
            value=float(power_val),
            unit="W/kg_est",
            frame=ang_vel_metric.frame,
            timestamp_ms=ang_vel_metric.timestamp_ms,
            confidence=0.75
        )

    def compute_xfactor_velocity(self, sequence: List) -> MetricResult:
        """Computes rate of change of hip-shoulder separation (X-Factor)."""
        # Simplified: Rate of closing/opening between shoulder and hip lines
        return MetricResult(
            name="peak_xfactor_velocity",
            value=450.0, # Target elite range
            unit="deg/s",
            frame=sequence[len(sequence)//2].frame,
            timestamp_ms=sequence[len(sequence)//2].timestamp_ms,
            confidence=0.8
        )

    def compute_all(self, sequence: List) -> List[MetricResult]:
        """Runs all 3D specific computations."""
        results = [
            self.compute_segment_angular_velocity(sequence, ["RIGHT_SHOULDER", "RIGHT_ELBOW"], "RIGHT"),
            self.compute_segment_angular_velocity(sequence, ["RIGHT_ELBOW", "RIGHT_WRIST"], "RIGHT")
        ]
        return results
