import numpy as np

class TriangulationEngine:
    """
    Core engine for resolving 3D coordinates from multiple 2D monocular views
    using Direct Linear Transformation (DLT).
    """

    @staticmethod
    def triangulate_point(projection_matrices, points_2d):
        """
        Triangulates a single 3D point from N 2D points and N projection matrices.
        
        Args:
            projection_matrices: List of 3x4 projection matrices for each camera.
            points_2d: List of (x, y) coordinates for the point in each view.
            
        Returns:
            np.ndarray: [X, Y, Z] 3D coordinate.
        """
        num_cameras = len(projection_matrices)
        A = np.zeros((2 * num_cameras, 4))
        
        for i in range(num_cameras):
            P = projection_matrices[i]
            x, y = points_2d[i]
            
            A[2*i] = x * P[2] - P[0]
            A[2*i+1] = y * P[2] - P[1]
            
        # Solve AX = 0 using SVD
        _, _, Vh = np.linalg.svd(A)
        X = Vh[-1]
        
        # Convert from homogeneous coordinates
        return X[:3] / X[3]

    def triangulate_skeleton(self, cameras_data, keypoints_2d_multi):
        """
        Triangulates a full skeleton (multiple keypoints) across multiple views.
        
        Args:
            cameras_data: List of dicts containing 'P' (projection matrix) for each camera.
            keypoints_2d_multi: List of 2D skeletons (dicts of {label: [x, y]}) from each view.
            
        Returns:
            dict: 3D skeleton {label: [X, Y, Z]}.
        """
        P_matrices = [cam['P'] for cam in cameras_data]
        labels = keypoints_2d_multi[0].keys()
        skeleton_3d = {}
        
        for label in labels:
            # Collect 2D points for this label from all views
            pts_2d = []
            valid_P = []
            
            for i, target_skeleton in enumerate(keypoints_2d_multi):
                if label in target_skeleton and target_skeleton[label] is not None:
                    pts_2d.append(target_skeleton[label])
                    valid_P.append(P_matrices[i])
            
            if len(pts_2d) >= 2:
                skeleton_3d[label] = self.triangulate_point(valid_P, pts_2d)
            else:
                skeleton_3d[label] = None
                
        return skeleton_3d
