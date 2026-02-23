import numpy as np
import logging
from typing import List, Dict, Optional
from qb_biomech.utils import FrameKeypoints, Landmark, midpoint

logger = logging.getLogger(__name__)

# H3.6M 17-joint standard format
# Index mapping:
# 0: Pelvis (Hip Center)
# 1: Right Hip
# 2: Right Knee
# 3: Right Ankle
# 4: Left Hip
# 5: Left Knee
# 6: Left Ankle
# 7: Spine (Mid-torso)
# 8: Neck (Shoulder Center)
# 9: Nose / Upper Head
# 10: Left Shoulder
# 11: Left Elbow
# 12: Left Wrist
# 13: Right Shoulder
# 14: Right Elbow
# 15: Right Wrist
# 16: Thorax (Optional, often 8 in some schemes)

class CoordinateMapper:
    """
    Maps MediaPipe (33 joints) to H3.6M (17 joints) for DL lifting.
    """
    
    @staticmethod
    def mediapipe_to_h36m(kp: FrameKeypoints) -> np.ndarray:
        """
        Converts 33 MediaPipe landmarks to a 17x2 numpy array (normalized x, y).
        H3.6M Order: 0:Hip, 1:RHip, 2:RKnee, 3:RAnkle, 4:LHip, 5:LKnee, 6:LAnkle, 
        7:Spine, 8:Neck, 9:Nose, 10:LSh, 11:LElb, 12:LWrist, 13:RSh, 14:RElb, 15:RWrist, 16:Thorax
        """
        h36m = np.zeros((17, 2))
        
        def gm(name):
            lm = kp.get_landmark(name)
            if not lm or lm.visibility < 0.3: return None
            return np.array([lm.x, lm.y])

        l_hip = gm("LEFT_HIP")
        r_hip = gm("RIGHT_HIP")
        l_sh = gm("LEFT_SHOULDER")
        r_sh = gm("RIGHT_SHOULDER")
        
        # 0: Hip Center (Root)
        if l_hip is not None and r_hip is not None:
            h36m[0] = (l_hip + r_hip) / 2.0
        
        # Right Leg
        r_knee = gm("RIGHT_KNEE")
        h36m[2] = r_knee if r_knee is not None else h36m[1]
        r_ankle = gm("RIGHT_ANKLE")
        h36m[3] = r_ankle if r_ankle is not None else h36m[2]
        
        # Left Leg
        h36m[4] = l_hip if l_hip is not None else h36m[0]
        l_knee = gm("LEFT_KNEE")
        h36m[5] = l_knee if l_knee is not None else h36m[4]
        l_ankle = gm("LEFT_ANKLE")
        h36m[6] = l_ankle if l_ankle is not None else h36m[5]
        
        # Shoulder Center (Neck)
        neck = h36m[0]
        if l_sh is not None and r_sh is not None:
            neck = (l_sh + r_sh) / 2.0
        h36m[8] = neck
        
        # 7: Spine (Lower)
        h36m[7] = h36m[0] * 0.75 + h36m[8] * 0.25
        
        # 9: Nose
        nose = gm("NOSE")
        h36m[9] = nose if nose is not None else h36m[8]
        
        # Left Arm
        h36m[10] = l_sh if l_sh is not None else neck
        l_elbow = gm("LEFT_ELBOW")
        h36m[11] = l_elbow if l_elbow is not None else h36m[10]
        l_wrist = gm("LEFT_WRIST")
        h36m[12] = l_wrist if l_wrist is not None else h36m[11]
        
        # Right Arm
        h36m[13] = r_sh if r_sh is not None else neck
        r_elbow = gm("RIGHT_ELBOW")
        h36m[14] = r_elbow if r_elbow is not None else h36m[13]
        r_wrist = gm("RIGHT_WRIST")
        h36m[15] = r_wrist if r_wrist is not None else h36m[14]
        
        # 16: Thorax (Upper Spine)
        h36m[16] = h36m[0] * 0.25 + h36m[8] * 0.75
        
        return h36m

    @staticmethod
    def normalize_h36m(h36m_2d: np.ndarray) -> (np.ndarray, np.ndarray, float):
        """
        Normalizes (N, 17, 2) sequence for DL input.
        Returns: (normalized_seq, root_trajectory, scale)
        """
        # 1. Root-center each frame
        root = h36m_2d[:, 0:1, :] # Pelvis
        centered = h36m_2d - root
        
        # 2. Scale invariant (optional but common)
        # We scale by the average hip-neck distance to maintain human proportions
        # Hip (0) to Neck (8)
        trunk_len = np.linalg.norm(centered[:, 8, :] - centered[:, 0, :], axis=-1)
        avg_scale = np.median(trunk_len)
        if avg_scale < 1e-6: avg_scale = 1.0
        
        normalized = centered / avg_scale
        return normalized, root, avg_scale

    @staticmethod
    def map_sequence(sequence: List[FrameKeypoints]) -> np.ndarray:
        """
        Maps a sequence of frames to (N, 17, 2).
        """
        return np.array([CoordinateMapper.mediapipe_to_h36m(f) for f in sequence])
