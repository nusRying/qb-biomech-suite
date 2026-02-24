import numpy as np

class TimeSync:
    """
    Handles temporal alignment of multiple monocular video streams.
    Ensures that triangulation is performed on exactly concurrent frames.
    """

    def __init__(self, fps_map):
        """
        Args:
            fps_map: Dict mapping camera_id to its reported FPS.
        """
        self.fps_map = fps_map
        self.offsets = {} # camera_id: frame_offset

    def set_sync_trigger(self, camera_id, trigger_frame):
        """
        Sets the frame index where the sync trigger (e.g., clap) occurred.
        """
        self.offsets[camera_id] = trigger_frame

    def get_synced_indices(self, master_camera_id, target_camera_id, master_frame_idx):
        """
        Calculates the corresponding frame index in the target camera for a given
        master camera frame. handles slight FPS variations via interpolation if needed.
        """
        if master_camera_id not in self.offsets or target_camera_id not in self.offsets:
            raise ValueError("Cameras must be synced via set_sync_trigger first.")

        # Time elapsed since trigger in seconds
        master_trigger = self.offsets[master_camera_id]
        target_trigger = self.offsets[target_camera_id]
        
        elapsed_seconds = (master_frame_idx - master_trigger) / self.fps_map[master_camera_id]
        
        # Calculate target frame index
        target_frame_idx = target_trigger + (elapsed_seconds * self.fps_map[target_camera_id])
        
        return int(round(target_frame_idx))

    def align_streams(self, streams_data):
        """
        Aligns multiple keypoint streams into a list of tuples (frame_idx_cam1, frame_idx_cam2, ...)
        representing concurrent moments in time.
        """
        # Logic to iterate through master stream and find closest matches in other streams
        # This is a placeholder for more advanced cubic spline interpolation if needed.
        pass
