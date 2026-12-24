import threading
import time

_lock = threading.Lock()
_frames = {}


def save_frame(camera_id, frame_bytes):
    with _lock:
        _frames[camera_id] = (bytes(frame_bytes), time.time())


def get_frame(camera_id, max_age=15):
    with _lock:
        item = _frames.get(camera_id)
        if not item:
            return None
        frame, received_at = item
        if time.time() - received_at > max_age:
            _frames.pop(camera_id, None)
            return None
        return frame
