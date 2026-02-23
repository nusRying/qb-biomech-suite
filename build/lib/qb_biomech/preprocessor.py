"""
Video preprocessing — FFmpeg metadata extraction, validation, and frame iteration.
"""

import json
import subprocess
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, Optional

import cv2
import numpy as np

from qb_biomech.config import QualityConfig

logger = logging.getLogger(__name__)


@dataclass
class VideoMetadata:
    """Extracted video metadata."""
    path: str
    width: int
    height: int
    fps: float
    duration_s: float
    total_frames: int
    codec: str
    file_size_bytes: int


@dataclass
class PreparedVideo:
    """Validated and prepared video ready for processing."""
    metadata: VideoMetadata
    path: str               # original or re-encoded path
    was_reencoded: bool


class VideoPreprocessor:
    """Validates video quality and extracts frames."""

    def __init__(self, config: Optional[QualityConfig] = None):
        self.config = config or QualityConfig()

    def extract_metadata(self, video_path: str) -> VideoMetadata:
        """Extract metadata using FFprobe."""
        path = Path(video_path)
        if not path.exists():
            raise FileNotFoundError(f"Video not found: {video_path}")

        cmd = [
            "ffprobe", "-v", "quiet",
            "-print_format", "json",
            "-show_streams", "-show_format",
            str(path)
        ]

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            probe = json.loads(result.stdout)
        except (subprocess.TimeoutExpired, json.JSONDecodeError, FileNotFoundError) as e:
            # Fallback to OpenCV if FFprobe not available
            logger.warning(f"FFprobe failed ({e}), falling back to OpenCV")
            return self._extract_metadata_opencv(video_path)

        # Find video stream
        video_stream = None
        for stream in probe.get("streams", []):
            if stream.get("codec_type") == "video":
                video_stream = stream
                break

        if video_stream is None:
            raise ValueError(f"No video stream found in: {video_path}")

        # Parse FPS from r_frame_rate (e.g., "30/1" or "30000/1001")
        fps_parts = video_stream.get("r_frame_rate", "30/1").split("/")
        fps = float(fps_parts[0]) / float(fps_parts[1]) if len(fps_parts) == 2 else 30.0

        duration = float(probe.get("format", {}).get("duration", 0))
        total_frames = int(video_stream.get("nb_frames", int(duration * fps)))

        return VideoMetadata(
            path=str(path),
            width=int(video_stream.get("width", 0)),
            height=int(video_stream.get("height", 0)),
            fps=round(fps, 2),
            duration_s=round(duration, 2),
            total_frames=total_frames,
            codec=video_stream.get("codec_name", "unknown"),
            file_size_bytes=int(probe.get("format", {}).get("size", path.stat().st_size)),
        )

    def _extract_metadata_opencv(self, video_path: str) -> VideoMetadata:
        """Fallback metadata extraction using OpenCV."""
        path = Path(video_path)
        cap = cv2.VideoCapture(str(path))

        if not cap.isOpened():
            raise ValueError(f"Cannot open video: {video_path}")

        try:
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            duration = total_frames / fps if fps > 0 else 0
            fourcc = int(cap.get(cv2.CAP_PROP_FOURCC))
            codec = "".join([chr((fourcc >> 8 * i) & 0xFF) for i in range(4)])

            return VideoMetadata(
                path=str(path),
                width=width,
                height=height,
                fps=round(fps, 2),
                duration_s=round(duration, 2),
                total_frames=total_frames,
                codec=codec,
                file_size_bytes=path.stat().st_size,
            )
        finally:
            cap.release()

    def validate(self, metadata: VideoMetadata) -> list[str]:
        """
        Validate video against quality thresholds.
        Returns list of failure reasons (empty = passed).
        """
        failures = []

        if metadata.height < self.config.min_resolution_height:
            failures.append(
                f"Resolution too low: {metadata.height}p "
                f"(minimum: {self.config.min_resolution_height}p)"
            )

        if metadata.fps < self.config.min_fps:
            failures.append(
                f"FPS too low: {metadata.fps} "
                f"(minimum: {self.config.min_fps})"
            )

        if metadata.duration_s < self.config.min_duration_s:
            failures.append(
                f"Video too short: {metadata.duration_s}s "
                f"(minimum: {self.config.min_duration_s}s)"
            )

        if metadata.duration_s > self.config.max_duration_s:
            failures.append(
                f"Video too long: {metadata.duration_s}s "
                f"(maximum: {self.config.max_duration_s}s)"
            )

        return failures

    def validate_and_prepare(self, video_path: str) -> PreparedVideo:
        """
        Full preprocessing: extract metadata, validate, prepare.
        Raises ValueError if video fails validation.
        """
        metadata = self.extract_metadata(video_path)
        failures = self.validate(metadata)

        if failures:
            raise ValueError(
                f"Video validation failed:\n" +
                "\n".join(f"  - {f}" for f in failures)
            )

        logger.info(
            f"Video validated: {metadata.width}x{metadata.height} @ "
            f"{metadata.fps}fps, {metadata.duration_s}s, {metadata.codec}"
        )

        return PreparedVideo(
            metadata=metadata,
            path=video_path,
            was_reencoded=False,
        )

    @staticmethod
    def iterate_frames(video_path: str,
                       start_frame: int = 0,
                       end_frame: Optional[int] = None,
                       resize_height: Optional[int] = None,
                       frame_skip: int = 1) -> Iterator[tuple[int, np.ndarray]]:
        """
        Yield (frame_index, frame_bgr) from video.

        Args:
            video_path: path to video file
            start_frame: first frame to yield
            end_frame: last frame to yield (None = all)
            resize_height: optional resize height (maintains aspect ratio)
            frame_skip: yield every Nth frame (1 = all)
        """
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video: {video_path}")

        try:
            if start_frame > 0:
                cap.set(cv2.CAP_PROP_POS_FRAMES, start_frame)

            frame_idx = start_frame
            while True:
                ret, frame = cap.read()
                if not ret:
                    break

                if end_frame is not None and frame_idx > end_frame:
                    break

                if (frame_idx - start_frame) % frame_skip == 0:
                    if resize_height is not None:
                        h, w = frame.shape[:2]
                        scale = resize_height / h
                        new_w = int(w * scale)
                        frame = cv2.resize(frame, (new_w, resize_height))

                    yield frame_idx, frame

                frame_idx += 1
        finally:
            cap.release()
