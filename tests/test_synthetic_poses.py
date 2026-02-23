"""
Synthetic pose tests — bulletproof geometry math with known inputs.
Also tests temporal smoothing, normalization, and confidence weighting.
"""

import math
import numpy as np
import pytest

from qb_biomech.utils import (
    Landmark, FrameKeypoints,
    compute_angle, compute_distance, compute_velocity, compute_speed,
    unwrap_angles, angle_to_vertical, midpoint,
)
from qb_biomech.temporal_smoother import TemporalSmoother, OneEuroFilter
from qb_biomech.body_normalizer import BodyFrameNormalizer
from qb_biomech.calibrator import DynamicCalibrator
from qb_biomech.config import SmootherConfig, CalibratorConfig


# =========================================================
# Geometry Tests
# =========================================================

class TestComputeAngle:
    """Test angle computation with known geometries."""

    def test_straight_arm_180(self):
        """Collinear points → 180°."""
        a = np.array([0, 0])
        b = np.array([1, 0])
        c = np.array([2, 0])
        assert abs(compute_angle(a, b, c) - 180.0) < 0.01

    def test_right_angle_90(self):
        """Perpendicular → 90°."""
        a = np.array([0, 1])
        b = np.array([0, 0])
        c = np.array([1, 0])
        assert abs(compute_angle(a, b, c) - 90.0) < 0.01

    def test_60_degree(self):
        """Equilateral triangle vertex → 60°."""
        a = np.array([0, 0])
        b = np.array([1, 0])
        c = np.array([0.5, math.sqrt(3) / 2])
        assert abs(compute_angle(a, b, c) - 60.0) < 0.1

    def test_45_degree(self):
        """Known 45°."""
        a = np.array([1, 0])
        b = np.array([0, 0])
        c = np.array([1, 1])
        assert abs(compute_angle(a, b, c) - 45.0) < 0.01

    def test_zero_angle(self):
        """Coincident points → 0°."""
        a = np.array([1, 0])
        b = np.array([0, 0])
        c = np.array([0, 0])
        assert compute_angle(a, b, c) == 0.0

    def test_3d_right_angle(self):
        """3D perpendicular → 90°."""
        a = np.array([1, 0, 0])
        b = np.array([0, 0, 0])
        c = np.array([0, 1, 0])
        assert abs(compute_angle(a, b, c) - 90.0) < 0.01


class TestComputeDistance:
    def test_unit_distance(self):
        assert abs(compute_distance(np.array([0, 0]), np.array([1, 0])) - 1.0) < 1e-9

    def test_diagonal(self):
        d = compute_distance(np.array([0, 0]), np.array([3, 4]))
        assert abs(d - 5.0) < 1e-9

    def test_zero_distance(self):
        assert compute_distance(np.array([5, 5]), np.array([5, 5])) == 0.0


class TestUnwrapAngles:
    def test_no_wrap(self):
        angles = np.array([10, 20, 30, 40, 50])
        result = unwrap_angles(angles)
        np.testing.assert_array_almost_equal(result, angles, decimal=1)

    def test_wrap_around(self):
        """170° → 175° → 179° → -179° → -175° should unwrap smoothly."""
        angles = np.array([170, 175, 179, -179, -175])
        result = unwrap_angles(angles)
        diffs = np.diff(result)
        # After unwrapping, no diff should exceed ~10°
        assert np.all(np.abs(diffs) < 10), f"Diffs too large: {diffs}"

    def test_continuous_rotation(self):
        """Full rotation should produce monotonically increasing values."""
        angles = np.array([0, 90, 179, -179, -90, 0])
        result = unwrap_angles(angles)
        # Should be roughly monotonically increasing
        diffs = np.diff(result)
        assert np.all(diffs > -10), f"Not monotonic: {diffs}"


class TestVelocity:
    def test_constant_velocity(self):
        """Constant velocity → all velocities equal."""
        positions = np.array([[0, 0], [1, 0], [2, 0], [3, 0], [4, 0]], dtype=float)
        vel = compute_velocity(positions, fps=1.0)
        speeds = compute_speed(vel)
        # Interior points should be exactly 1.0
        np.testing.assert_almost_equal(speeds[1:-1], 1.0, decimal=5)

    def test_stationary(self):
        positions = np.array([[5, 5], [5, 5], [5, 5]], dtype=float)
        vel = compute_velocity(positions, fps=30.0)
        speeds = compute_speed(vel)
        np.testing.assert_array_almost_equal(speeds, 0.0)


# =========================================================
# Temporal Smoother Tests
# =========================================================

def _make_landmark(x=0, y=0, z=0, vis=0.9, name="TEST", lid=0):
    return Landmark(id=lid, name=name, x=x, y=y, z=z,
                    world_x=x, world_y=y, world_z=z, visibility=vis)


def _make_frame_keypoints(frame_idx, landmarks, fps=30):
    return FrameKeypoints(
        frame=frame_idx,
        timestamp_ms=(frame_idx / fps) * 1000,
        landmarks=landmarks,
    )


class TestOneEuroFilter:
    def test_constant_input(self):
        """Constant input → output equals input."""
        filt = OneEuroFilter()
        results = [filt.filter(5.0, t * 0.033) for t in range(100)]
        assert abs(results[-1] - 5.0) < 0.01

    def test_reduces_jitter(self):
        """Noisy input → output has lower variance."""
        np.random.seed(42)
        raw = 5.0 + np.random.normal(0, 0.5, 100)
        filt = OneEuroFilter(min_cutoff=1.0, beta=0.01)
        filtered = [filt.filter(float(v), t * 0.033) for t, v in enumerate(raw)]
        assert np.std(filtered[10:]) < np.std(raw[10:])  # skip warmup


class TestTemporalSmoother:
    def test_smoother_preserves_length(self):
        """Output should have same number of frames as input."""
        keypoints = [
            _make_frame_keypoints(i, [
                _make_landmark(x=0.5 + np.random.normal(0, 0.01), y=0.5)
            ])
            for i in range(20)
        ]
        smoother = TemporalSmoother(SmootherConfig(method="one_euro"))
        result = smoother.smooth(keypoints)
        assert len(result) == len(keypoints)

    def test_savgol_smoother(self):
        """Savitzky-Golay should reduce noise."""
        np.random.seed(42)
        keypoints = [
            _make_frame_keypoints(i, [
                _make_landmark(x=0.5 + np.sin(i * 0.1) + np.random.normal(0, 0.05))
            ])
            for i in range(30)
        ]
        smoother = TemporalSmoother(SmootherConfig(method="savgol"))
        result = smoother.smooth(keypoints)

        raw_x = [kp.landmarks[0].x for kp in keypoints]
        smooth_x = [kp.landmarks[0].x for kp in result]

        # Smoothed should have lower variance from the true signal
        true = [0.5 + np.sin(i * 0.1) for i in range(30)]
        raw_error = np.std(np.array(raw_x) - np.array(true))
        smooth_error = np.std(np.array(smooth_x) - np.array(true))
        assert smooth_error < raw_error


# =========================================================
# Body Frame Normalizer Tests
# =========================================================

class TestBodyFrameNormalizer:
    def _make_full_body(self, scale=1.0, offset_x=0.0, offset_y=0.0):
        """Create a simple full-body pose at given scale and offset."""
        landmarks = []
        # Simplified body: nose at top, hips in middle, ankles at bottom
        body_points = {
            "NOSE": (0.5 * scale + offset_x, 0.2 * scale + offset_y),
            "LEFT_SHOULDER": (0.4 * scale + offset_x, 0.35 * scale + offset_y),
            "RIGHT_SHOULDER": (0.6 * scale + offset_x, 0.35 * scale + offset_y),
            "LEFT_HIP": (0.45 * scale + offset_x, 0.55 * scale + offset_y),
            "RIGHT_HIP": (0.55 * scale + offset_x, 0.55 * scale + offset_y),
            "LEFT_ANKLE": (0.43 * scale + offset_x, 0.9 * scale + offset_y),
            "RIGHT_ANKLE": (0.57 * scale + offset_x, 0.9 * scale + offset_y),
        }
        for i, name in enumerate(body_points):
            x, y = body_points[name]
            landmarks.append(_make_landmark(x=x, y=y, name=name, lid=i))

        # Pad remaining landmarks
        from qb_biomech.utils import LANDMARK_NAMES
        existing = set(body_points.keys())
        for i, name in enumerate(LANDMARK_NAMES):
            if name not in existing:
                landmarks.append(_make_landmark(x=0.5, y=0.5, name=name, lid=len(landmarks)))

        return _make_frame_keypoints(0, landmarks)

    def test_different_scales_produce_similar_output(self):
        """Same pose at different 'zoom levels' → similar normalized coords."""
        normalizer = BodyFrameNormalizer()

        kp_near = [self._make_full_body(scale=1.0)]
        kp_far = [self._make_full_body(scale=0.5, offset_x=0.25, offset_y=0.25)]

        norm_near = normalizer.normalize(kp_near)
        norm_far = normalizer.normalize(kp_far)

        # After normalization, the relative positions should be very similar
        # Compare nose position relative to mid-hip (which is now 0,0)
        nose_near = norm_near[0].get_landmark("NOSE")
        nose_far = norm_far[0].get_landmark("NOSE")

        if nose_near and nose_far:
            # They should be close (within tolerance for floating point)
            assert abs(nose_near.y - nose_far.y) < 0.05, \
                f"Nose Y differs: {nose_near.y} vs {nose_far.y}"


# =========================================================
# Calibrator Tests
# =========================================================

class TestDynamicCalibrator:
    def test_known_shoulder_width(self):
        """Known shoulder pixel distance → correct meter output."""
        config = CalibratorConfig(reference_shoulder_width_m=0.40)
        calibrator = DynamicCalibrator(config)

        # Create keypoints with known shoulder distance
        keypoints = []
        for i in range(10):
            landmarks = [
                _make_landmark(x=0.4, y=0.3, name="LEFT_SHOULDER", lid=11, vis=0.95),
                _make_landmark(x=0.6, y=0.3, name="RIGHT_SHOULDER", lid=12, vis=0.95),
                _make_landmark(x=0.45, y=0.5, name="LEFT_HIP", lid=23, vis=0.9),
                _make_landmark(x=0.55, y=0.5, name="RIGHT_HIP", lid=24, vis=0.9),
            ]
            # Pad with other landmarks
            from qb_biomech.utils import LANDMARK_NAMES
            existing = {"LEFT_SHOULDER", "RIGHT_SHOULDER", "LEFT_HIP", "RIGHT_HIP"}
            for j, name in enumerate(LANDMARK_NAMES):
                if name not in existing:
                    landmarks.append(_make_landmark(name=name, lid=j))
            keypoints.append(_make_frame_keypoints(i, landmarks))

        result = calibrator.calibrate(keypoints)
        assert result.valid

        # Shoulder distance in normalized coords = 0.6 - 0.4 = 0.2
        # Scale should be 0.40 / 0.2 = 2.0 m per norm unit
        assert abs(result.scale_m_per_norm - 2.0) < 0.01

        # Test conversion
        assert abs(calibrator.to_meters(0.1) - 0.2) < 0.01  # 0.1 norm = 0.2m


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
