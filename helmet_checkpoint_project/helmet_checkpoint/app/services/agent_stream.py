import threading
import time

_lock = threading.Lock()
_frames = {}


def save_frame(camera_id, frame_bytes):
    with _lock:
        _frames[camera_id] = (bytes(frame_bytes), time.time())


def get_frame_status(camera_id, max_age=15):
    with _lock:
        item = _frames.get(camera_id)
        if not item:
            return {"available": False, "age_seconds": None}
        age = max(0.0, time.time() - item[1])
        return {
            "available": age <= max_age,
            "age_seconds": round(age, 1),
        }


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
