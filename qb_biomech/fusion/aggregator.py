from qb_biomech.fusion.triangulation import TriangulationEngine
from qb_biomech.fusion.time_sync import TimeSync

class PoseAggregator:
    """
    High-level aggregator that consumes multiple keypoint streams and 
    fuses them into a unified 3D skeleton.
    """

    def __init__(self, cameras_data, fps_map):
        """
        Args:
            cameras_data: List of dicts with 'id' and 'P' (projection matrix).
            fps_map: Dict mapping camera_id to FPS.
        """
        self.triangulation_engine = TriangulationEngine()
        self.time_sync = TimeSync(fps_map)
        self.cameras_data = cameras_data
        self.camera_map = {cam['id']: cam for cam in cameras_data}

    def set_sync_points(self, sync_offsets):
        """
        Sets the trigger frames for all cameras.
        Args:
            sync_offsets: Dict {camera_id: trigger_frame_idx}
        """
        for cam_id, frame_idx in sync_offsets.items():
            self.time_sync.set_sync_trigger(cam_id, frame_idx)

    def process_frames(self, multi_stream_keypoints, master_cam_id):
        """
        Synchronizes and triangulates a full multi-view session.
        
        Args:
            multi_stream_keypoints: Dict {cam_id: List of 2D Skeletons}
            master_cam_id: The ID of the primary reference camera.
            
        Returns:
            List of 3D skeletons.
        """
        master_stream = multi_stream_keypoints[master_cam_id]
        fused_3d_stream = []

        for master_idx in range(len(master_stream)):
            # 1. Find concurrent frames in other views
            concurrent_skeletons = []
            active_cameras = []
            
            for cam_id, stream in multi_stream_keypoints.items():
                try:
                    target_idx = self.time_sync.get_synced_indices(master_cam_id, cam_id, master_idx)
                    if 0 <= target_idx < len(stream):
                        concurrent_skeletons.append(stream[target_idx])
                        active_cameras.append(self.camera_map[cam_id])
                except Exception:
                    continue # Skip camera if not synced or error

            # 2. Triangulate if we have at least 2 views
            if len(concurrent_skeletons) >= 2:
                skeleton_3d = self.triangulation_engine.triangulate_skeleton(
                    active_cameras, 
                    concurrent_skeletons
                )
                fused_3d_stream.append(skeleton_3d)
            else:
                fused_3d_stream.append(None)

        return fused_3d_stream
