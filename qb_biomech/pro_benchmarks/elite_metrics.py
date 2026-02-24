"""
Elite Biomechanical Benchmarks
Dataset derived from sports science literature (ASMI, professional kinematics studies).
Categorized into Elite (NFL), Collegiate (D1), and Developing.
"""

PRO_BENCHMARKS = {
    "shoulder_rotation_velocity": {
        "unit": "deg/s",
        "labels": ["Elite", "Collegiate", "Developing"],
        "thresholds": [1100, 950, 800],
        "description": "Peak angular velocity of the shoulder during the acceleration phase."
    },
    "hip_shoulder_separation": {
        "unit": "degrees",
        "labels": ["Elite", "Collegiate", "Developing"],
        "thresholds": [45, 35, 25],
        "description": "The angular difference between the hip and shoulder axis at maximum external rotation."
    },
    "trunk_tilt_at_release": {
        "unit": "degrees",
        "labels": ["Elite", "Collegiate", "Developing"],
        "thresholds": [25, 20, 15],
        "description": "Lateral trunk tilt toward the off-hand side at the moment of ball release."
    },
    "elbow_height_at_release": {
        "unit": "ratio_to_shoulder",
        "labels": ["Elite", "Collegiate", "Developing"],
        "thresholds": [1.0, 0.9, 0.8],
        "description": "Height of the elbow relative to the shoulder line at release. Elite level is at or slightly above shoulder level."
    }
}

RECOMMENDED_DRILLS = {
    "low_shoulder_velocity": [
        {"name": "External Rotation Isometric", "description": "Strengthen the rotator cuff to support higher acceleration speeds."},
        {"name": "Weighted Ball Pulldowns", "description": "Optimize late-phase acceleration mechanics."}
    ],
    "low_hip_shoulder_separation": [
        {"name": "Torque Squat Drills", "description": "Focus on keeping the upper body closed while the hips initiate the rotation."},
        {"name": "Step-Over Throws", "description": "Enhance lead-leg block and pelvic rotation."}
    ],
    "low_trunk_tilt": [
        {"name": "Wall Tilt Drills", "description": "Improve lateral spinal mobility for better power transfer."},
        {"name": "Slanted Board Throws", "description": "Force the body into a professional lateral tilt posture."}
    ],
    "low_elbow_height": [
        {"name": "Target Lead Drills", "description": "Place a target higher than eye level to force a proper elbow-up release path."},
        {"name": "Half-Kneeling Throws", "description": "Limit hip movement to focus on high elbow positioning."}
    ]
}
