"""
Pose estimation — MediaPipe Pose wrapper with MoveNet fallback.
Outputs raw (un-smoothed) keypoints for downstream processing.
"""

import logging
from typing import Optional

import cv2
import numpy as np
import mediapipe as mp

from qb_biomech.config import PoseEstimatorConfig
from qb_biomech.utils import (
    Landmark, FrameKeypoints, LANDMARK_NAMES,
)

logger = logging.getLogger(__name__)


class PoseEstimator:
    """
    Wraps MediaPipe Pose to extract 33 landmarks per frame.
    Outputs raw keypoints — temporal smoothing is handled downstream.
    """

    MODEL_VERSION = "mediapipe_pose_v0.10"

    def __init__(self, config: Optional[PoseEstimatorConfig] = None):
        self.config = config or PoseEstimatorConfig()
        self._pose = None

    @property
    def model_version(self) -> str:
        return self.MODEL_VERSION

    def _init_mediapipe(self):
        """Lazy-init MediaPipe to avoid import-time GPU allocation."""
        if self._pose is None:
            self._pose = mp.solutions.pose.Pose(
                static_image_mode=False,
                model_complexity=self.config.model_complexity,
                min_detection_confidence=self.config.min_detection_confidence,
                min_tracking_confidence=self.config.min_tracking_confidence,
                enable_segmentation=False,
            )

    def extract_from_frames(
        self,
        frames: list[tuple[int, np.ndarray]],
        fps: float,
    ) -> list[FrameKeypoints]:
        """
        Extract pose keypoints from a list of (frame_index, bgr_image) tuples.

        Args:
            frames: list of (frame_idx, bgr_frame)
            fps: video FPS for timestamp calculation

        Returns:
            List of FrameKeypoints, one per frame where pose was detected.
        """
        self._init_mediapipe()
        all_keypoints = []

        for frame_idx, bgr_frame in frames:
            frame_kp = self._process_frame(bgr_frame, frame_idx, fps)
            if frame_kp is not None:
                all_keypoints.append(frame_kp)

        logger.info(
            f"Extracted keypoints from {len(all_keypoints)}/{len(frames)} frames"
        )
        return all_keypoints

    def extract_sequence(
        self,
        video_path: str,
        action_window: "ActionWindow",
        fps: Optional[float] = None
    ) -> list[FrameKeypoints]:
        """
        High-level wrapper to extract keypoints from an ActionWindow.
        """
        # If fps is not provided, we extract it from the video metadata if possible
        # but usually it's passed from the pipeline meta
        effective_fps = fps if fps is not None else 30.0
        return self.extract_from_video(
            video_path=video_path,
            fps=effective_fps,
            start_frame=action_window.start_frame,
            end_frame=action_window.end_frame
        )

    def extract_from_video(
        self,
        video_path: str,
        fps: float,
        start_frame: int = 0,
        end_frame: Optional[int] = None,
    ) -> list[FrameKeypoints]:
        """
        Extract keypoints directly from a video file.

        Args:
            video_path: path to video
            fps: video FPS
            start_frame: first frame to process
            end_frame: last frame to process (None = all)

        Returns:
            List of FrameKeypoints
        """
        self._init_mediapipe()
        all_keypoints = []

        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video: {video_path}")

        try:
            if start_frame > 0:
                cap.set(cv2.CAP_PROP_POS_FRAMES, start_frame)

            frame_idx = start_frame
            while True:
                ret, bgr_frame = cap.read()
                if not ret:
                    break
                if end_frame is not None and frame_idx > end_frame:
                    break

                frame_kp = self._process_frame(bgr_frame, frame_idx, fps)
                if frame_kp is not None:
                    all_keypoints.append(frame_kp)

                frame_idx += 1
        finally:
            cap.release()

        logger.info(
            f"Extracted keypoints from {len(all_keypoints)} frames "
            f"(range: {start_frame}-{frame_idx})"
        )
        return all_keypoints

    def _process_frame(
        self,
        bgr_frame: np.ndarray,
        frame_idx: int,
        fps: float,
    ) -> Optional[FrameKeypoints]:
        """Process a single BGR frame through MediaPipe."""
        rgb_frame = cv2.cvtColor(bgr_frame, cv2.COLOR_BGR2RGB)
        results = self._pose.process(rgb_frame)

        if results.pose_landmarks is None:
            return None

        landmarks = []
        pose_lm = results.pose_landmarks.landmark
        world_lm = results.pose_world_landmarks.landmark if results.pose_world_landmarks else None

        for i, lm in enumerate(pose_lm):
            name = LANDMARK_NAMES[i] if i < len(LANDMARK_NAMES) else f"LANDMARK_{i}"

            world_x, world_y, world_z = 0.0, 0.0, 0.0
            if world_lm and i < len(world_lm):
                world_x = world_lm[i].x
                world_y = world_lm[i].y
                world_z = world_lm[i].z

            landmarks.append(Landmark(
                id=i,
                name=name,
                x=lm.x,
                y=lm.y,
                z=lm.z,
                world_x=world_x,
                world_y=world_y,
                world_z=world_z,
                visibility=lm.visibility,
            ))

        timestamp_ms = (frame_idx / fps) * 1000.0 if fps > 0 else 0.0

        return FrameKeypoints(
            frame=frame_idx,
            timestamp_ms=round(timestamp_ms, 1),
            landmarks=landmarks,
        )

    def close(self):
        """Release MediaPipe resources."""
        if self._pose is not None:
            self._pose.close()
            self._pose = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
