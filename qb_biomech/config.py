"""
Centralized configuration — all tuneable thresholds in one place.
Override via environment variables or by subclassing.
"""

from dataclasses import dataclass, field


@dataclass
class PoseEstimatorConfig:
    """MediaPipe Pose settings."""
    model: str = "mediapipe"                # "mediapipe" or "movenet"
    min_detection_confidence: float = 0.5
    min_tracking_confidence: float = 0.5
    model_complexity: int = 2               # 0=lite, 1=full, 2=heavy


@dataclass
class SmootherConfig:
    """Temporal smoothing settings."""
    method: str = "one_euro"                # "one_euro" or "savgol"
    # One-Euro Filter
    one_euro_min_cutoff: float = 1.7
    one_euro_beta: float = 0.3
    one_euro_d_cutoff: float = 1.0
    # Savitzky-Golay
    savgol_window: int = 7
    savgol_poly: int = 3


@dataclass
class CalibratorConfig:
    """Dynamic calibration settings."""
    reference_shoulder_width_m: float = 0.395   # avg adult male biacromial
    min_visibility_for_reference: float = 0.8
    hip_shoulder_ratio_tolerance: float = 0.20  # 20% deviation = warning


@dataclass
class QualityConfig:
    """Clip quality check thresholds."""
    min_resolution_height: int = 720
    min_fps: int = 24
    min_duration_s: float = 2.0
    max_duration_s: float = 60.0
    blur_threshold: float = 100.0               # Laplacian variance
    min_person_detection_ratio: float = 0.70     # 70% of frames
    min_avg_visibility: float = 0.6
    min_lighting_intensity: float = 40.0
    max_lighting_intensity: float = 220.0
    max_bone_length_cv: float = 0.15             # depth consistency


@dataclass
class MetricsConfig:
    """Metrics computation settings."""
    min_confidence_accept: float = 0.3      # below = reject metric
    min_confidence_full_weight: float = 0.6 # below = downweight
    # Reference ranges for M1 metrics
    elbow_angle_range: tuple = (85, 110)    # degrees
    trunk_lean_range: tuple = (15, 35)      # degrees
    wrist_velocity_range: tuple = (10, 18)  # m/s


@dataclass
class ActionWindowConfig:
    """Two-pass action window detection."""
    lowres_height: int = 360
    frame_skip: int = 3
    padding_s: float = 0.5                  # expand window ±0.5s


@dataclass
class PipelineConfig:
    """Master config aggregating all sub-configs."""
    pose: PoseEstimatorConfig = field(default_factory=PoseEstimatorConfig)
    smoother: SmootherConfig = field(default_factory=SmootherConfig)
    calibrator: CalibratorConfig = field(default_factory=CalibratorConfig)
    quality: QualityConfig = field(default_factory=QualityConfig)
    metrics: MetricsConfig = field(default_factory=MetricsConfig)
    action_window: ActionWindowConfig = field(default_factory=ActionWindowConfig)
