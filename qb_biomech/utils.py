"""
Geometry helpers, I/O utilities, and shared data structures.
All angle/vector math lives here so downstream modules stay clean.
"""

import math
from dataclasses import dataclass, field
from typing import Optional, List, Dict

import numpy as np


# ---------------------------------------------------------------------------
# Data Structures
# ---------------------------------------------------------------------------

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
class Landmark:
    """Single pose landmark with normalized + world coords."""
    id: int
    name: str
    x: float           # normalized 0-1
    y: float           # normalized 0-1
    z: float           # depth estimate
    world_x: float     # meters (MediaPipe world coords)
    world_y: float     # meters
    world_z: float     # meters
    visibility: float  # 0-1 confidence


@dataclass
class FrameKeypoints:
    """All landmarks for a single frame."""
    frame: int
    timestamp_ms: float
    landmarks: list[Landmark]
    avg_visibility: float = 0.0

    def __post_init__(self):
        if self.landmarks and self.avg_visibility == 0.0:
            vis = [lm.visibility for lm in self.landmarks]
            self.avg_visibility = sum(vis) / len(vis) if vis else 0.0

    def get_landmark(self, name: str) -> Optional[Landmark]:
        """Get landmark by name (e.g., 'RIGHT_WRIST')."""
        for lm in self.landmarks:
            if lm.name == name:
                return lm
        return None


@dataclass
class QualityResult:
    """Result of a single quality check."""
    name: str
    passed: bool
    reason: str
    score: float = 1.0


@dataclass
class QualityReport:
    """Aggregate quality report for a clip."""
    verdict: str            # "PASS", "WARN", "FAIL"
    checks: list[QualityResult]
    reasons: list[str] = field(default_factory=list)


@dataclass
class MetricResult:
    """A computed biomechanical measurement."""
    name: str
    value: float
    unit: str
    frame: int
    timestamp_ms: float
    confidence: float
    reference_range: Optional[tuple] = None
    status: str = "N/A"

@dataclass
class BiomechanicsScore:
    """Professional score card with A-F grade and categorical breakdown."""
    overall_score: float
    grade: str
    category_scores: Dict[str, float]
    insights: List[str]

@dataclass
class KineticChainResult:
    """Result of sequence analysis (Hips -> Trunk -> Arm)."""
    sequence: List[str]
    timing_score: float


@dataclass
class ActionWindow:
    """Detected action window from two-pass processing."""
    start_frame: int
    end_frame: int
    start_s: float
    end_s: float
    confidence: float


@dataclass
class PerformanceLog:
    """Timing data for pipeline profiling."""
    timings: dict = field(default_factory=dict)  # step_name -> ms
    frames_processed: int = 0
    fps_throughput: float = 0.0

    @property
    def total_ms(self) -> float:
        return sum(self.timings.values())


@dataclass
class CameraProfile:
    """Camera angle metadata (future-proofing for multi-angle)."""
    type: str = "single"
    angle_estimate: str = "unknown"     # side, rear, front, oblique
    confidence: float = 0.0
    recommendation: Optional[str] = None


@dataclass
class PipelineResult:
    """Full bundle of pose data, metrics, and quality reports."""
    status: str  # "success", "failed"
    pipeline_version: str = "1.0.0"
    model_version: str = ""
    error: Optional[str] = None
    
    # Core Data
    metadata: Optional[VideoMetadata] = None
    landmarks: Optional[List[FrameKeypoints]] = None
    
    # Advanced 3D / Events
    events: Optional[List] = None
    kinetics: Optional[KineticChainResult] = None
    scoring: Optional[BiomechanicsScore] = None
    metrics: List[MetricResult] = field(default_factory=list)
    
    # Exports
    report_path: Optional[str] = None
    debug_video_path: Optional[str] = None
    
    # Debug / Quality
    quality: Optional[QualityReport] = None
    action_window: Optional[ActionWindow] = None
    performance: Optional[PerformanceLog] = None
    calibration_info: Optional[Dict] = None
    camera_profile: Optional[CameraProfile] = None
    coach_report: Optional[Dict] = None


# ---------------------------------------------------------------------------
# MediaPipe Landmark Names (33 landmarks)
# ---------------------------------------------------------------------------

LANDMARK_NAMES = [
    "NOSE",
    "LEFT_EYE_INNER", "LEFT_EYE", "LEFT_EYE_OUTER",
    "RIGHT_EYE_INNER", "RIGHT_EYE", "RIGHT_EYE_OUTER",
    "LEFT_EAR", "RIGHT_EAR",
    "MOUTH_LEFT", "MOUTH_RIGHT",
    "LEFT_SHOULDER", "RIGHT_SHOULDER",
    "LEFT_ELBOW", "RIGHT_ELBOW",
    "LEFT_WRIST", "RIGHT_WRIST",
    "LEFT_PINKY", "RIGHT_PINKY",
    "LEFT_INDEX", "RIGHT_INDEX",
    "LEFT_THUMB", "RIGHT_THUMB",
    "LEFT_HIP", "RIGHT_HIP",
    "LEFT_KNEE", "RIGHT_KNEE",
    "LEFT_ANKLE", "RIGHT_ANKLE",
    "LEFT_HEEL", "RIGHT_HEEL",
    "LEFT_FOOT_INDEX", "RIGHT_FOOT_INDEX",
]


# ---------------------------------------------------------------------------
# Geometry Helpers
# ---------------------------------------------------------------------------

def compute_angle(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> float:
    """
    Compute angle at point B formed by vectors BA and BC.

    Args:
        a, b, c: 2D or 3D coordinate arrays (the joint positions).
                 b is the vertex of the angle.

    Returns:
        Angle in degrees [0, 180].
    """
    ba = np.asarray(a, dtype=np.float64) - np.asarray(b, dtype=np.float64)
    bc = np.asarray(c, dtype=np.float64) - np.asarray(b, dtype=np.float64)

    dot = np.dot(ba, bc)
    mag_ba = np.linalg.norm(ba)
    mag_bc = np.linalg.norm(bc)

    if mag_ba < 1e-9 or mag_bc < 1e-9:
        return 0.0

    cos_angle = np.clip(dot / (mag_ba * mag_bc), -1.0, 1.0)
    return math.degrees(math.acos(cos_angle))


def compute_distance(a: np.ndarray, b: np.ndarray) -> float:
    """Euclidean distance between two points."""
    return float(np.linalg.norm(
        np.asarray(a, dtype=np.float64) - np.asarray(b, dtype=np.float64)
    ))


def compute_velocity(positions: np.ndarray, fps: float) -> np.ndarray:
    """
    Compute velocity from position array via central finite differences.

    Args:
        positions: shape (N, D) — N frames, D dimensions
        fps: frames per second

    Returns:
        velocities: shape (N, D), same size as input (forward/backward diff at edges)
    """
    positions = np.asarray(positions, dtype=np.float64)
    dt = 1.0 / fps

    if len(positions) < 2:
        return np.zeros_like(positions)

    vel = np.zeros_like(positions)
    # Central difference for interior
    vel[1:-1] = (positions[2:] - positions[:-2]) / (2 * dt)
    # Forward/backward for edges
    vel[0] = (positions[1] - positions[0]) / dt
    vel[-1] = (positions[-1] - positions[-2]) / dt

    return vel


def compute_speed(velocities: np.ndarray) -> np.ndarray:
    """
    Compute scalar speed from velocity vectors.

    Args:
        velocities: shape (N, D)

    Returns:
        speeds: shape (N,) — magnitude of each velocity vector
    """
    return np.linalg.norm(velocities, axis=-1)


def unwrap_angles(angle_series: np.ndarray) -> np.ndarray:
    """
    Unwrap angle series to prevent 179° → -179° discontinuities.
    Critical for rotational velocity calculations.

    Args:
        angle_series: angles in degrees

    Returns:
        Unwrapped angles in degrees (continuous)
    """
    rads = np.radians(np.asarray(angle_series, dtype=np.float64))
    unwrapped = np.unwrap(rads)
    return np.degrees(unwrapped)


def angle_to_vertical(a: np.ndarray, b: np.ndarray) -> float:
    """
    Compute angle between line AB and the vertical axis (Y-down in image coords).

    Args:
        a, b: 2D points (x, y). Vertical = (0, -1) for image coords.

    Returns:
        Angle in degrees [0, 180].
    """
    ab = np.asarray(b, dtype=np.float64) - np.asarray(a, dtype=np.float64)
    vertical = np.array([0.0, -1.0])  # image coords: Y points down

    dot = np.dot(ab, vertical)
    mag = np.linalg.norm(ab)

    if mag < 1e-9:
        return 0.0

    cos_angle = np.clip(dot / mag, -1.0, 1.0)
    return math.degrees(math.acos(cos_angle))


def calculate_3d_confidence(
    avg_visibility: float,
    bone_stability: float,
    temporal_smoothness: float
) -> float:
    """
    Computes a composite reliability score for 3D reconstruction.
    """
    score = (avg_visibility * bone_stability * temporal_smoothness) ** (1/3)
    return float(np.clip(score, 0.0, 1.0))


def midpoint(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Midpoint between two points."""
    return (np.asarray(a, dtype=np.float64) + np.asarray(b, dtype=np.float64)) / 2.0


def landmark_to_array(lm: Landmark, use_world: bool = False) -> np.ndarray:
    """Convert Landmark to numpy array (2D or 3D)."""
    if use_world:
        return np.array([lm.world_x, lm.world_y, lm.world_z])
    return np.array([lm.x, lm.y, lm.z])


def landmark_to_2d(lm: Landmark) -> np.ndarray:
    """Convert Landmark to 2D numpy array (x, y only)."""
    return np.array([lm.x, lm.y])


# ---------------------------------------------------------------------------
# Pipeline Timer
# ---------------------------------------------------------------------------

import time


class PipelineTimer:
    """Context-manager based timing for pipeline stages."""

    def __init__(self):
        self._timings: dict[str, float] = {}
        self._start: float = 0.0

    class _TimerContext:
        def __init__(self, timer: "PipelineTimer", name: str):
            self.timer = timer
            self.name = name
            self.start = 0.0

        def __enter__(self):
            self.start = time.perf_counter()
            return self

        def __exit__(self, *args):
            elapsed_ms = (time.perf_counter() - self.start) * 1000
            self.timer._timings[self.name] = elapsed_ms

    def track(self, name: str) -> _TimerContext:
        return self._TimerContext(self, name)

    def results(self, frames_processed: int = 0) -> PerformanceLog:
        total = sum(self._timings.values())
        fps = (frames_processed / (total / 1000)) if total > 0 and frames_processed > 0 else 0.0
        return PerformanceLog(
            timings=dict(self._timings),
            frames_processed=frames_processed,
            fps_throughput=round(fps, 1),
        )
