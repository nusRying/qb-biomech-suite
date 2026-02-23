"""
Temporal smoothing — One-Euro Filter + Savitzky-Golay.
Applied to raw keypoints BEFORE any metric computation.
"""

import copy
import math
import logging
from typing import Optional

import numpy as np
from scipy.signal import savgol_filter

from qb_biomech.config import SmootherConfig
from qb_biomech.utils import FrameKeypoints

logger = logging.getLogger(__name__)


class OneEuroFilter:
    """
    Low-latency jitter filter with speed-adaptive cutoff.

    At low speed  → aggressive smoothing (removes jitter)
    At high speed → light smoothing (preserves sharp motions like a throw)

    Reference: Casiez et al., "1€ Filter", CHI 2012
    """

    def __init__(self, min_cutoff: float = 1.7, beta: float = 0.3, d_cutoff: float = 1.0):
        self.min_cutoff = min_cutoff
        self.beta = beta
        self.d_cutoff = d_cutoff
        self._x_prev: Optional[float] = None
        self._dx_prev: float = 0.0
        self._t_prev: Optional[float] = None

    def _smoothing_factor(self, te: float, cutoff: float) -> float:
        r = 2.0 * math.pi * cutoff * te
        return r / (r + 1.0)

    def filter(self, x: float, t: float) -> float:
        """
        Filter a single value at timestamp t.

        Args:
            x: raw value
            t: timestamp in seconds

        Returns:
            Smoothed value
        """
        if self._t_prev is None:
            # First sample — no filtering possible
            self._x_prev = x
            self._dx_prev = 0.0
            self._t_prev = t
            return x

        te = t - self._t_prev
        if te <= 0:
            te = 1e-6  # prevent division by zero

        # Derivative (speed) estimation
        a_d = self._smoothing_factor(te, self.d_cutoff)
        dx = (x - self._x_prev) / te
        dx_hat = a_d * dx + (1.0 - a_d) * self._dx_prev

        # Adaptive cutoff based on speed
        cutoff = self.min_cutoff + self.beta * abs(dx_hat)
        a = self._smoothing_factor(te, cutoff)

        # Filtered value
        x_hat = a * x + (1.0 - a) * self._x_prev

        self._x_prev = x_hat
        self._dx_prev = dx_hat
        self._t_prev = t

        return x_hat

    def reset(self):
        """Reset filter state for a new trajectory."""
        self._x_prev = None
        self._dx_prev = 0.0
        self._t_prev = None


class TemporalSmoother:
    """
    Applies temporal smoothing to all landmark trajectories.
    Must run BEFORE any metric computation.
    """

    def __init__(self, config: Optional[SmootherConfig] = None):
        self.config = config or SmootherConfig()

    def smooth_sequence(self, keypoints: list[FrameKeypoints]) -> list[FrameKeypoints]:
        """Alias for smooth() used by the main pipeline."""
        return self.smooth(keypoints)

    def smooth(self, keypoints: list[FrameKeypoints]) -> list[FrameKeypoints]:
        """
        Smooth all landmark coordinates across frames.
        Does NOT smooth visibility scores (kept raw for confidence weighting).

        Args:
            keypoints: raw keypoints from pose estimator

        Returns:
            New list of FrameKeypoints with smoothed coordinates
        """
        if len(keypoints) < 3:
            return copy.deepcopy(keypoints)

        if self.config.method == "one_euro":
            return self._smooth_one_euro(keypoints)
        elif self.config.method == "savgol":
            return self._smooth_savgol(keypoints)
        else:
            raise ValueError(f"Unknown smoothing method: {self.config.method}")

    def _smooth_one_euro(self, keypoints: list[FrameKeypoints]) -> list[FrameKeypoints]:
        """Apply One-Euro filter per landmark per axis."""
        n_frames = len(keypoints)
        n_landmarks = len(keypoints[0].landmarks)
        smoothed = copy.deepcopy(keypoints)

        # Axes to smooth: x, y, z, world_x, world_y, world_z
        axes = ["x", "y", "z", "world_x", "world_y", "world_z"]

        for lm_idx in range(n_landmarks):
            for axis in axes:
                filt = OneEuroFilter(
                    min_cutoff=self.config.one_euro_min_cutoff,
                    beta=self.config.one_euro_beta,
                    d_cutoff=self.config.one_euro_d_cutoff,
                )

                for f_idx in range(n_frames):
                    src_lm = keypoints[f_idx].landmarks[lm_idx]
                    t = keypoints[f_idx].timestamp_ms / 1000.0  # seconds

                    raw_val = getattr(src_lm, axis)
                    filtered_val = filt.filter(raw_val, t)
                    setattr(smoothed[f_idx].landmarks[lm_idx], axis, filtered_val)

        logger.info(f"One-Euro smoothed {n_landmarks} landmarks × {len(axes)} axes × {n_frames} frames")
        return smoothed

    def _smooth_savgol(self, keypoints: list[FrameKeypoints]) -> list[FrameKeypoints]:
        """Apply Savitzky-Golay filter per landmark per axis (batch mode)."""
        n_frames = len(keypoints)
        n_landmarks = len(keypoints[0].landmarks)
        smoothed = copy.deepcopy(keypoints)

        window = min(self.config.savgol_window, n_frames)
        if window % 2 == 0:
            window -= 1
        if window < 3:
            return smoothed

        poly = min(self.config.savgol_poly, window - 1)
        axes = ["x", "y", "z", "world_x", "world_y", "world_z"]

        for lm_idx in range(n_landmarks):
            for axis in axes:
                signal = np.array([
                    getattr(keypoints[f].landmarks[lm_idx], axis)
                    for f in range(n_frames)
                ])

                filtered = savgol_filter(signal, window, poly)

                for f_idx in range(n_frames):
                    setattr(smoothed[f_idx].landmarks[lm_idx], axis, float(filtered[f_idx]))

        logger.info(
            f"Savitzky-Golay smoothed {n_landmarks} landmarks × {len(axes)} axes "
            f"(window={window}, poly={poly})"
        )
        return smoothed
