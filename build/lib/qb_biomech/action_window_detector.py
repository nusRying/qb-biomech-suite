"""
Two-pass action window detection.
Pass 1: low-res, sparse scan to find the throwing action window.
Pass 2 uses only this window at full resolution.
"""

import logging
from typing import Optional

import cv2
import numpy as np
import mediapipe as mp

from qb_biomech.config import ActionWindowConfig
from qb_biomech.utils import ActionWindow

logger = logging.getLogger(__name__)


class ActionWindowDetector:
    """
    Pass 1: Rapidly scan video at low resolution to find the 'action window' —
    the 2-3 second segment where the throwing motion occurs.

    Uses wrist velocity spike as the primary signal.
    """

    def __init__(self, config: Optional[ActionWindowConfig] = None):
        self.config = config or ActionWindowConfig()

    def detect(self, video_path: str, fps: float, total_frames: int) -> ActionWindow:
        """
        Low-res scan to find action window.

        Strategy:
        1. Process at low resolution (360p), every Nth frame
        2. Track right wrist position over time
        3. Compute wrist velocity (finite differences)
        4. Find peak velocity region
        5. Expand window by ±padding

        Args:
            video_path: path to video
            fps: video FPS
            total_frames: total frame count

        Returns:
            ActionWindow with start/end frames
        """
        wrist_positions = []
        frame_indices = []

        pose = mp.solutions.pose.Pose(
            static_image_mode=False,
            model_complexity=0,  # Lite model for speed
            min_detection_confidence=0.3,
            min_tracking_confidence=0.3,
        )

        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video: {video_path}")

        try:
            frame_idx = 0
            while True:
                ret, frame = cap.read()
                if not ret:
                    break

                # Skip frames for speed
                if frame_idx % self.config.frame_skip != 0:
                    frame_idx += 1
                    continue

                # Resize to low-res
                h, w = frame.shape[:2]
                scale = self.config.lowres_height / h
                small = cv2.resize(frame, (int(w * scale), self.config.lowres_height))

                # Process
                rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
                results = pose.process(rgb)

                if results.pose_landmarks:
                    # Track right wrist (landmark 16)
                    rw = results.pose_landmarks.landmark[16]
                    if rw.visibility > 0.3:
                        wrist_positions.append((rw.x, rw.y))
                        frame_indices.append(frame_idx)

                frame_idx += 1
        finally:
            cap.release()
            pose.close()

        # Fallback: if not enough wrist data, use entire video
        if len(wrist_positions) < 5:
            logger.warning("Insufficient wrist data — using full video as action window")
            return ActionWindow(
                start_frame=0,
                end_frame=total_frames - 1,
                start_s=0.0,
                end_s=total_frames / fps if fps > 0 else 0,
                confidence=0.3,
            )

        # Compute wrist velocity
        positions = np.array(wrist_positions)
        velocities = np.diff(positions, axis=0)
        speeds = np.linalg.norm(velocities, axis=1)

        # Find peak speed region
        peak_idx = int(np.argmax(speeds))

        # Map back to frame indices
        peak_frame = frame_indices[peak_idx + 1]  # +1 because diff reduces length

        # Expand window by padding
        padding_frames = int(self.config.padding_s * fps)
        start_frame = max(0, peak_frame - padding_frames)
        end_frame = min(total_frames - 1, peak_frame + padding_frames)

        # Also include some context around the peak
        # Look for the start of the windup: where speed starts rising
        threshold = np.mean(speeds) + 0.5 * np.std(speeds)
        active_region = speeds > threshold

        if np.any(active_region):
            active_indices = np.where(active_region)[0]
            action_start = frame_indices[max(0, active_indices[0])]
            action_end = frame_indices[min(len(frame_indices) - 1, active_indices[-1] + 1)]

            # Use the wider of the two windows
            start_frame = max(0, min(start_frame, action_start - padding_frames))
            end_frame = min(total_frames - 1, max(end_frame, action_end + padding_frames))

        start_s = start_frame / fps if fps > 0 else 0
        end_s = end_frame / fps if fps > 0 else 0

        # Confidence based on how clear the velocity peak is
        peak_ratio = float(speeds[peak_idx] / np.mean(speeds)) if np.mean(speeds) > 0 else 1
        confidence = min(peak_ratio / 5.0, 1.0)  # peaks 5x above mean → 100%

        window = ActionWindow(
            start_frame=start_frame,
            end_frame=end_frame,
            start_s=round(start_s, 2),
            end_s=round(end_s, 2),
            confidence=round(confidence, 3),
        )

        logger.info(
            f"Action window: frames {start_frame}-{end_frame} "
            f"({end_s - start_s:.1f}s), confidence={confidence:.2f}, "
            f"saved {100*(1 - (end_frame-start_frame)/total_frames):.0f}% processing"
        )
        return window
