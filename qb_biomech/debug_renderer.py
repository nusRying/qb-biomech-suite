"""
Debug video renderer — creates annotated video with skeleton overlays,
confidence bar, live angle meter, and quality warnings.
"""

import logging
from pathlib import Path
from typing import Optional

import cv2
import numpy as np

from qb_biomech.utils import FrameKeypoints, MetricResult, QualityReport, LANDMARK_NAMES

logger = logging.getLogger(__name__)

# MediaPipe Pose bone connections for skeleton drawing
SKELETON_CONNECTIONS = [
    # Torso
    ("LEFT_SHOULDER", "RIGHT_SHOULDER"),
    ("LEFT_SHOULDER", "LEFT_HIP"),
    ("RIGHT_SHOULDER", "RIGHT_HIP"),
    ("LEFT_HIP", "RIGHT_HIP"),
    # Left arm
    ("LEFT_SHOULDER", "LEFT_ELBOW"),
    ("LEFT_ELBOW", "LEFT_WRIST"),
    # Right arm
    ("RIGHT_SHOULDER", "RIGHT_ELBOW"),
    ("RIGHT_ELBOW", "RIGHT_WRIST"),
    # Left leg
    ("LEFT_HIP", "LEFT_KNEE"),
    ("LEFT_KNEE", "LEFT_ANKLE"),
    # Right leg
    ("RIGHT_HIP", "RIGHT_KNEE"),
    ("RIGHT_KNEE", "RIGHT_ANKLE"),
]


class DebugVideoRenderer:
    """Renders annotated debug video with pose overlays and metrics."""

    def __init__(self):
        self.font = cv2.FONT_HERSHEY_SIMPLEX
        self.font_scale = 0.5
        self.font_thickness = 1

    def render(
        self,
        video_path: str,
        keypoints: list,
        metrics: list,
        quality: QualityReport,
        output_path: str,
        events: Optional[list] = None,
        scoring: Optional[object] = None,
        kinetics: Optional[object] = None,
    ) -> str:
        """
        Create annotated debug video.

        Overlays:
        - Skeleton with visibility-colored bones
        - Confidence bar (top-right)
        - Live angle meter at elbow
        - Quality warnings (bottom banner)

        Args:
            video_path: original video
            keypoints: smoothed keypoints
            metrics: computed metrics
            quality: quality report
            output_path: where to save annotated video

        Returns:
            Path to output video
        """
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video: {video_path}")

        fps = cap.get(cv2.CAP_PROP_FPS) or 30
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

        # Ensure output directory exists
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)

        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        writer = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

        if not writer.isOpened():
            raise ValueError(f"Cannot create output video: {output_path}")

        # Build frame→keypoints lookup
        kp_lookup = {kp.frame: kp for kp in keypoints}

        # Find release frame from metrics
        release_frame = None
        for m in metrics:
            if m.name == "wrist_peak_velocity":
                release_frame = m.frame
                break

        # Compute per-frame angles for live display
        elbow_angles = self._compute_per_frame_elbow_angles(keypoints)

        try:
            frame_idx = 0
            while True:
                ret, frame = cap.read()
                if not ret:
                    break

                kp = kp_lookup.get(frame_idx)

                if kp:
                    # Draw skeleton
                    self._draw_skeleton(frame, kp, width, height)

                    # Draw confidence bar
                    self._draw_confidence_bar(frame, kp.avg_visibility, width)

                    # Draw elbow angle meter
                    if frame_idx in elbow_angles:
                        self._draw_angle_meter(
                            frame, kp, elbow_angles[frame_idx], width, height
                        )

                    # Draw event marker at release
                    if release_frame and frame_idx == release_frame:
                        self._draw_event_marker(frame, "RELEASE", width, height)

                # Draw quality warnings on failed frames
                if kp and kp.avg_visibility < 0.5:
                    self._draw_warning_banner(
                        frame, "⚠ LOW CONFIDENCE", width, height
                    )

                # Draw metrics summary overlay (bottom-left)
                if metrics:
                    self._draw_metrics_summary(frame, metrics, height)

                writer.write(frame)
                frame_idx += 1

        finally:
            cap.release()
            writer.release()

        logger.info(f"Debug video saved: {output_path} ({frame_idx} frames)")
        return output_path

    def _draw_skeleton(
        self, frame: np.ndarray, kp: FrameKeypoints, w: int, h: int
    ):
        """Draw skeleton with visibility-colored bones and joints."""
        lm_positions = {}

        for lm in kp.landmarks:
            px = int(lm.x * w)
            py = int(lm.y * h)
            lm_positions[lm.name] = (px, py, lm.visibility)

            # Draw joint dot — color by visibility
            color = self._visibility_color(lm.visibility)
            radius = 4 if lm.visibility > 0.5 else 2
            cv2.circle(frame, (px, py), radius, color, -1)

        # Draw bones
        for lm_a, lm_b in SKELETON_CONNECTIONS:
            if lm_a in lm_positions and lm_b in lm_positions:
                pa = lm_positions[lm_a]
                pb = lm_positions[lm_b]
                avg_vis = (pa[2] + pb[2]) / 2
                color = self._visibility_color(avg_vis)
                thickness = 2 if avg_vis > 0.5 else 1
                cv2.line(frame, (pa[0], pa[1]), (pb[0], pb[1]), color, thickness)

    def _draw_confidence_bar(
        self, frame: np.ndarray, visibility: float, w: int
    ):
        """Draw confidence bar in top-right corner."""
        bar_width = 120
        bar_height = 16
        x = w - bar_width - 15
        y = 15

        # Background
        cv2.rectangle(frame, (x, y), (x + bar_width, y + bar_height),
                       (40, 40, 40), -1)

        # Filled portion
        fill_w = int(bar_width * visibility)
        color = self._visibility_color(visibility)
        cv2.rectangle(frame, (x, y), (x + fill_w, y + bar_height), color, -1)

        # Border
        cv2.rectangle(frame, (x, y), (x + bar_width, y + bar_height),
                       (200, 200, 200), 1)

        # Text
        text = f"{visibility*100:.0f}%"
        cv2.putText(frame, text, (x + bar_width + 5, y + 13),
                    self.font, 0.4, (255, 255, 255), 1)

    def _draw_angle_meter(
        self, frame: np.ndarray, kp: FrameKeypoints,
        angle: float, w: int, h: int
    ):
        """Draw arc at elbow joint with angle value."""
        elbow = kp.get_landmark("RIGHT_ELBOW")
        shoulder = kp.get_landmark("RIGHT_SHOULDER")
        wrist = kp.get_landmark("RIGHT_WRIST")

        if not all([elbow, shoulder, wrist]):
            return

        ex, ey = int(elbow.x * w), int(elbow.y * h)

        # Draw arc
        radius = 30
        # Compute start and end angles for the arc
        sx, sy = int(shoulder.x * w), int(shoulder.y * h)
        wx, wy = int(wrist.x * w), int(wrist.y * h)

        angle_to_shoulder = np.degrees(np.arctan2(sy - ey, sx - ex))
        angle_to_wrist = np.degrees(np.arctan2(wy - ey, wx - ex))

        start = min(angle_to_shoulder, angle_to_wrist)
        end = max(angle_to_shoulder, angle_to_wrist)

        color = (0, 255, 255)  # yellow
        cv2.ellipse(frame, (ex, ey), (radius, radius), 0, start, end, color, 2)

        # Draw angle text near elbow
        text = f"{angle:.0f} deg"
        text_x = ex + 35
        text_y = ey - 5

        # Text background
        (tw, th), _ = cv2.getTextSize(text, self.font, 0.45, 1)
        cv2.rectangle(frame, (text_x - 2, text_y - th - 2),
                       (text_x + tw + 2, text_y + 4), (0, 0, 0), -1)
        cv2.putText(frame, text, (text_x, text_y),
                    self.font, 0.45, color, 1)

    def _draw_event_marker(
        self, frame: np.ndarray, event_name: str, w: int, h: int
    ):
        """Flash event marker at center-top of frame."""
        text = f">> {event_name} <<"
        (tw, th), _ = cv2.getTextSize(text, self.font, 0.8, 2)
        x = (w - tw) // 2
        y = 60

        # Background
        cv2.rectangle(frame, (x - 10, y - th - 10),
                       (x + tw + 10, y + 10), (0, 0, 180), -1)
        cv2.putText(frame, text, (x, y), self.font, 0.8, (255, 255, 255), 2)

    def _draw_warning_banner(
        self, frame: np.ndarray, text: str, w: int, h: int
    ):
        """Draw warning banner at bottom of frame."""
        banner_h = 30
        y = h - banner_h - 10

        cv2.rectangle(frame, (10, y), (w - 10, y + banner_h),
                       (0, 0, 180), -1)
        cv2.putText(frame, text, (20, y + 20), self.font, 0.5,
                    (255, 255, 255), 1)

    def _draw_metrics_summary(
        self, frame: np.ndarray, metrics: list[MetricResult], h: int
    ):
        """Draw compact metrics summary in bottom-left corner."""
        y = h - 20 - len(metrics) * 22
        x = 15

        # Semi-transparent background
        overlay = frame.copy()
        cv2.rectangle(overlay, (x - 5, y - 15),
                       (x + 280, y + len(metrics) * 22 + 5),
                       (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)

        for m in metrics:
            line = f"{m.name}: {m.value} {m.unit} (conf: {m.confidence:.0%})"
            color = (0, 255, 0) if m.confidence > 0.6 else (0, 200, 255)
            cv2.putText(frame, line, (x, y), self.font, 0.38, color, 1)
            y += 22

    def _compute_per_frame_elbow_angles(
        self, keypoints: list[FrameKeypoints]
    ) -> dict[int, float]:
        """Pre-compute elbow angle for each frame for live display."""
        angles = {}
        for kp in keypoints:
            shoulder = kp.get_landmark("RIGHT_SHOULDER")
            elbow = kp.get_landmark("RIGHT_ELBOW")
            wrist = kp.get_landmark("RIGHT_WRIST")

            if all([shoulder, elbow, wrist]):
                from qb_biomech.utils import compute_angle, landmark_to_array
                angle = compute_angle(
                    landmark_to_array(shoulder),
                    landmark_to_array(elbow),
                    landmark_to_array(wrist),
                )
                angles[kp.frame] = angle

        return angles

    @staticmethod
    def _visibility_color(visibility: float) -> tuple[int, int, int]:
        """Green (high vis) → Yellow → Red (low vis)."""
        if visibility > 0.7:
            return (0, 220, 0)   # green
        elif visibility > 0.4:
            return (0, 200, 255) # yellow/orange
        else:
            return (0, 0, 220)   # red
    def _draw_top_down_view(self, frame, kp):
        """Draws an X-Z (depth) skeletal view in the corner."""
        h, w = frame.shape[:2]
        size = 150
        cv2.rectangle(frame, (10, h-size-10), (size+10, h-10), (50, 50, 50), -1)
        # Skeleton mapping logic here...

    def _draw_status_panel(self, frame, quality, scoring):
        # Grade card overlay logic
        pass

    def _draw_events(self, frame, events, current_frame):
        # Event marker logic
        pass

    def _draw_metrics_list(self, frame, metrics):
        # Metrics list logic
        pass
