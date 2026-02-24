import numpy as np

class CameraCalibration:
    """
    Manages camera intrinsic and extrinsic parameters to generate 
    3x4 projection matrices (P) for triangulation.
    """

    @staticmethod
    def create_projection_matrix(K, R, t):
        """
        Creates a 3x4 projection matrix P = K[R | t]
        
        Args:
            K: 3x3 Intrinsic matrix (focal length, principal point).
            R: 3x3 Rotation matrix (extrinsic).
            t: 3x1 Translation vector (extrinsic).
            
        Returns:
            np.ndarray: 3x4 Projection matrix.
        """
        # Form [R | t] matrix
        Rt = np.hstack((R, t.reshape(3, 1)))
        # P = K * [R | t]
        return np.dot(K, Rt)

    @staticmethod
    def get_rotation_matrix(rx, ry, rz):
        """
        Generates a 3x3 rotation matrix from Euler angles (in degrees).
        """
        rx, ry, rz = np.radians([rx, ry, rz])
        
        Rx = np.array([[1, 0, 0],
                       [0, np.cos(rx), -np.sin(rx)],
                       [0, np.sin(rx), np.cos(rx)]])
                       
        Ry = np.array([[np.cos(ry), 0, np.sin(ry)],
                       [0, 1, 0],
                       [-np.sin(ry), 0, np.cos(ry)]])
                       
        Rz = np.array([[np.cos(rz), -np.sin(rz), 0],
                       [np.sin(rz), np.cos(rz), 0],
                       [0, 0, 1]])
                       
        return np.dot(Rz, np.dot(Ry, Rx))

    def setup_stereo_pair(self, width, height, field_of_view_deg):
        """
        Helper to setup a standard Side + Rear view for testing.
        """
        f = (width / 2) / np.tan(np.radians(field_of_view_deg / 2))
        K = np.array([[f, 0, width/2],
                      [0, f, height/2],
                      [0, 0, 1]])
                      
        # Camera 1 (Master - Side View)
        R1 = self.get_rotation_matrix(0, 0, 0)
        t1 = np.array([0, 0, 5]) # 5 meters back
        P1 = self.create_projection_matrix(K, R1, t1)
        
        # Camera 2 (Rear View - 90 deg rotation)
        R2 = self.get_rotation_matrix(0, 90, 0)
        t2 = np.array([5, 0, 0]) # 5 meters to the side
        P2 = self.create_projection_matrix(K, R2, t2)
        
        return [
            {'id': 'side', 'P': P1, 'K': K},
            {'id': 'rear', 'P': P2, 'K': K}
        ]
