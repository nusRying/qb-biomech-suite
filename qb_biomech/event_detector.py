import numpy as np
import logging
from dataclasses import dataclass
from enum import Enum
from typing import List, Optional

logger = logging.getLogger(__name__)

class ThrowState(Enum):
    PRE_SET = 0
    STRIDE_PLANT = 1
    MAX_EXTERNAL_ROTATION = 2
    BALL_RELEASE = 3
    FOLLOW_THROUGH = 4

@dataclass
class Event:
    frame_idx: int
    state: ThrowState
    confidence: float
    timestamp_ms: float

class EventDetector:
    """Detects key throwing events from 3D pose sequence."""
    
    def __init__(self, fps: float = 30.0):
        self.fps = fps

    def detect_all(self, keypoints: List) -> List[Event]:
        """Detects sequence of events: Stride Plant, MER, Release."""
        if len(keypoints) < 5:
            return []

        events = []
        
        # 1. Detect Ball Release (Wrist peak velocity)
        wrist_speeds = []
        for i in range(1, len(keypoints)):
            prev = keypoints[i-1].get_landmark("RIGHT_WRIST")
            curr = keypoints[i].get_landmark("RIGHT_WRIST")
            if prev and curr:
                dist = np.linalg.norm([curr.x - prev.x, curr.y - prev.y, curr.z - prev.z])
                wrist_speeds.append(dist)
            else:
                wrist_speeds.append(0)
        
        if wrist_speeds:
            peak_idx = int(np.argmax(wrist_speeds))
            events.append(Event(
                frame_idx=keypoints[peak_idx].frame,
                state=ThrowState.BALL_RELEASE,
                confidence=0.9,
                timestamp_ms=keypoints[peak_idx].timestamp_ms
            ))
            
        # 2. Detect Stride Plant (Simplified foot-to-ground contact)
        # In a real system, we'd look for vertical acceleration zero-crossing
        # For now, we'll place it 15 frames BEFORE release as a heuristic
        stride_idx = max(0, peak_idx - 15) if wrist_speeds else 0
        events.append(Event(
            frame_idx=keypoints[stride_idx].frame,
            state=ThrowState.STRIDE_PLANT,
            confidence=0.7,
            timestamp_ms=keypoints[stride_idx].timestamp_ms
        ))

        return events
