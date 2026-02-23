"""
Body-frame coordinate normalization.
Transforms landmarks into a body-relative reference frame so metrics
are invariant to camera distance, zoom, and cropping.
"""

import copy
import logging
from typing import Optional

import numpy as np

from qb_biomech.utils import FrameKeypoints

logger = logging.getLogger(__name__)


class BodyFrameNormalizer:
    """
    Normalizes coordinates into a body-relative frame:
      - Origin = mid-hip point
      - Scale  = body height (ankle → nose distance)

    After normalization, body height ≈ 1.0 regardless of filming conditions.
    Stride length of 0.7 = 70% of body height.
    """

    # Landmark names for reference points
    LEFT_HIP = "LEFT_HIP"
    RIGHT_HIP = "RIGHT_HIP"
    LEFT_ANKLE = "LEFT_ANKLE"
    RIGHT_ANKLE = "RIGHT_ANKLE"
    NOSE = "NOSE"

    def normalize_sequence(self, keypoints: list[FrameKeypoints]) -> list[FrameKeypoints]:
        """Alias for normalize() used by the main pipeline."""
        return self.normalize(keypoints)

    def normalize(self, keypoints: list[FrameKeypoints]) -> list[FrameKeypoints]:
        """
        Normalize all keypoints to body-relative frame.

        Per frame:
        1. Compute mid-hip as origin
        2. Compute body height (lowest ankle → nose)
        3. Translate so mid-hip = (0, 0, 0)
        4. Scale by 1/body_height

        Both normalized (x, y, z) and world coords are transformed.

        Args:
            keypoints: smoothed keypoints

        Returns:
            New list with body-frame normalized coordinates
        """
        if not keypoints:
            return []

        normalized = copy.deepcopy(keypoints)

        for f_idx, frame_kp in enumerate(normalized):
            origin, body_height = self._compute_frame_reference(frame_kp)

            if body_height < 1e-6:
                # Cannot normalize — body not fully visible
                continue

            scale = 1.0 / body_height

            for lm in frame_kp.landmarks:
                # Normalize screen coordinates
                lm.x = (lm.x - origin[0]) * scale
                lm.y = (lm.y - origin[1]) * scale
                lm.z = (lm.z - origin[2]) * scale

                # Normalize world coordinates
                lm.world_x = (lm.world_x - origin[0]) * scale
                lm.world_y = (lm.world_y - origin[1]) * scale
                lm.world_z = (lm.world_z - origin[2]) * scale

        logger.info(f"Body-frame normalized {len(normalized)} frames")
        return normalized

    def _compute_frame_reference(
        self, frame_kp: FrameKeypoints
    ) -> tuple[np.ndarray, float]:
        """
        Compute origin (mid-hip) and body height for one frame.

        Returns:
            (origin_xyz, body_height) — both in normalized coords
        """
        l_hip = frame_kp.get_landmark(self.LEFT_HIP)
        r_hip = frame_kp.get_landmark(self.RIGHT_HIP)
        l_ankle = frame_kp.get_landmark(self.LEFT_ANKLE)
        r_ankle = frame_kp.get_landmark(self.RIGHT_ANKLE)
        nose = frame_kp.get_landmark(self.NOSE)

        # Default origin if hips not found
        origin = np.array([0.0, 0.0, 0.0])
        body_height = 1.0  # fallback

        if l_hip and r_hip:
            origin = np.array([
                (l_hip.x + r_hip.x) / 2,
                (l_hip.y + r_hip.y) / 2,
                (l_hip.z + r_hip.z) / 2,
            ])

        # Body height = distance from lowest ankle to nose
        if nose and (l_ankle or r_ankle):
            nose_pos = np.array([nose.x, nose.y])

            if l_ankle and r_ankle:
                # Use the lower ankle (higher Y in image coords)
                ankle_y = max(l_ankle.y, r_ankle.y)
                ankle_x = l_ankle.x if l_ankle.y > r_ankle.y else r_ankle.x
            elif l_ankle:
                ankle_x, ankle_y = l_ankle.x, l_ankle.y
            else:
                ankle_x, ankle_y = r_ankle.x, r_ankle.y

            ankle_pos = np.array([ankle_x, ankle_y])
            body_height = float(np.linalg.norm(nose_pos - ankle_pos))

        return origin, body_height

    def get_body_height_pixels(
        self, frame_kp: FrameKeypoints, frame_height: int
    ) -> Optional[float]:
        """
        Get body height in pixels (for calibration cross-validation).

        Args:
            frame_kp: single frame keypoints (pre-normalization)
            frame_height: video frame height in pixels
        """
        _, body_height_norm = self._compute_frame_reference(frame_kp)
        if body_height_norm < 1e-6:
            return None
        return body_height_norm * frame_height
