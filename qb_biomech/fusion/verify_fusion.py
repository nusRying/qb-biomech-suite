import numpy as np
from qb_biomech.fusion.triangulation import TriangulationEngine
from qb_biomech.fusion.calibration import CameraCalibration

def verify_fusion_logic():
    print("--- Multi-View Fusion Verification Simulation ---")
    
    engine = TriangulationEngine()
    calib = CameraCalibration()
    
    # 1. Setup two synthetic cameras (Side + Rear)
    # Master K matrix (f=1000, 1080p center at 960,540)
    f = 1000
    K = np.array([[f, 0, 960], [0, f, 540], [0, 0, 1]])
    
    # Cam 1: Side view (Located at Z=-10, looking at +Z)
    R1 = calib.get_rotation_matrix(0, 0, 0)
    t1 = np.array([0, 0, 10]) # Xc = Xw + 0, Yc = Yw + 0, Zc = Zw + 10
    P1 = calib.create_projection_matrix(K, R1, t1)
    
    # Cam 2: Rear view (Located at X=10, looking at -X)
    # Rotate 90 deg around Y so Z_cam is -X_world
    R2 = calib.get_rotation_matrix(0, 90, 0)
    t2 = np.array([0, 0, 10]) # Translation in camera space after rotation 
    # Actually, let's just manually define a clear P2
    # P2 = K [R2 | t2_world_origin_in_cam_space]
    # For a camera at (10, 0, 0) looking at (0, 0, 0):
    # R coordinates: Xc = Zw, Yc = Yw, Zc = -Xw + 10
    R_rear = np.array([[0, 0, 1],
                       [0, 1, 0],
                       [-1, 0, 0]])
    t_rear = np.array([0, 0, 10]) # Camera Z = -Xw + 10. Origin is at Z=10.
    P2 = calib.create_projection_matrix(K, R_rear, t_rear)
    
    # 2. Define a ground truth 3D point (e.g., throwing arm at [1.0, 1.5, 0.0])
    # Must be in front of both cameras: 
    # Cam 1 needs Zw + 10 > 0 -> Zw > -10 (0.0 is ok)
    # Cam 2 needs -Xw + 10 > 0 -> Xw < 10 (1.0 is ok)
    GT_POINT = np.array([1.0, 1.5, 0.0, 1.0]) 
    
    # 3. Project to 2D in both cameras
    pts2d_cam1 = np.dot(P1, GT_POINT)
    pts2d_cam1 = pts2d_cam1[:2] / pts2d_cam1[2]
    
    pts2d_cam2 = np.dot(P2, GT_POINT)
    pts2d_cam2 = pts2d_cam2[:2] / pts2d_cam2[2]
    
    print(f"Ground Truth 3D: {GT_POINT[:3]}")
    print(f"Cam 1 (Side) 2D: {pts2d_cam1}")
    print(f"Cam 2 (Rear) 2D: {pts2d_cam2}")
    
    # 4. Triangulate back to 3D
    resolved_3d = engine.triangulate_point([P1, P2], [pts2d_cam1, pts2d_cam2])
    
    print(f"Resolved 3D:     {resolved_3d}")
    
    # 5. Calculate error
    error = np.linalg.norm(GT_POINT[:3] - resolved_3d)
    print(f"Triangulation Error: {error:.2e} meters")
    
    if error < 1e-10:
        print("\n✅ VERIFICATION SUCCESS: Math is sub-millimeter accurate.")
    else:
        print("\n❌ VERIFICATION FAILURE: Detection of mathematical drift.")

if __name__ == "__main__":
    verify_fusion_logic()
