import cv2
import json
import time
import threading
import logging
import os
from pathlib import Path
from datetime import datetime, timezone
from .. import db
from ..models import Detection
from .event_bus import publish
from ..detector.detector import HelmetDetector
from ..detector.visualizer import draw_detections

log = logging.getLogger("camera")


class CameraWorker:
    def __init__(self, config):
        self.config = config
        self.lock = threading.Lock()
        self.frame = None
        self.status = {"online": False, "fps": 0, "last_frame": None, "reconnects": 0, "message": "รอเริ่มทำงาน"}
        self.stop_event = threading.Event()
        self.thread = None
        self.detector = HelmetDetector()
        self.last_saved = {}

    def start(self):
        if self.thread and self.thread.is_alive():
            return
        self.stop_event.clear()
        self.thread = threading.Thread(target=self.run, daemon=True, name=self.config["id"])
        self.thread.start()

    def stop(self):
        self.stop_event.set()

    def get_frame(self):
        with self.lock:
            return None if self.frame is None else self.frame.copy()

    def run(self):
        delay = 1
        while not self.stop_event.is_set():
            source = self.config.get("source", 0)
            cap = None
            try:
                cap = cv2.VideoCapture(int(source) if str(source).isdigit() else source)
                cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                if not cap.isOpened():
                    raise RuntimeError("เปิดแหล่งภาพไม่ได้")
                if self.detector.model is None:
                    self.status.update(online=False, message=self.detector.error)
                    raise RuntimeError(self.detector.error)
                self.status.update(online=True, message="กำลังตรวจจับ")
                delay = 1
                last = time.time()
                while not self.stop_event.is_set():
                    ok, frame = cap.read()
                    if not ok or frame is None:
                        raise RuntimeError("ไม่ได้รับภาพจากกล้อง")
                    results = self.detector.detect(frame)
                    annotated = draw_detections(frame, results)
                    now = time.time()
                    fps = 1 / max(now - last, .001)
                    last = now
                    with self.lock:
                        self.frame = annotated
                    self.status.update(online=True, fps=round(fps, 1), last_frame=datetime.now(timezone.utc).isoformat(), message="กำลังตรวจจับ")
                    self.save_events(frame, results)
            except Exception as exc:
                log.exception("กล้อง %s: %s", self.config["id"], exc)
                self.status.update(online=False, message=str(exc)[:180], reconnects=self.status["reconnects"] + 1)
                publish({"type": "camera_status", "camera_id": self.config["id"], "status": self.status})
                self.stop_event.wait(delay)
                delay = min(delay * 2, 30)
            finally:
                if cap:
                    cap.release()
        self.status.update(online=False, message="ปิดการทำงาน")

    def save_events(self, frame, results):
        for item in results:
            if item["class_name"] != "no_helmet":
                continue
            key = item.get("track_id")
            if key is None:
                key = item["class_name"]
            now = time.time()
            if now - self.last_saved.get(key, 0) < float(self.config.get("cooldown", 8)):
                continue
            self.last_saved[key] = now
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            folder = Path(os.getenv("EVIDENCE_DIR", "data/evidence")) / self.config["id"]
            folder.mkdir(parents=True, exist_ok=True)
            path = folder / f"{stamp}.jpg"
            cv2.imwrite(str(path), frame)
            try:
                with self.app.app_context():
                    row = Detection(camera_id=self.config["id"], camera_name=self.config.get("name"),
                                    class_name=item["class_name"], confidence=item["confidence"],
                                    evidence_path=str(path), track_id=str(item.get("track_id") or ""))
                    db.session.add(row)
                    db.session.commit()
                    publish({"type": "detection", "id": row.id, "camera_id": row.camera_id, "camera_name": row.camera_name,
                             "class_name": row.class_name, "confidence": row.confidence, "occurred_at": row.occurred_at.isoformat(),
                             "image": f"/api/history/{row.id}/thumbnail"})
            except Exception:
                log.exception("บันทึกเหตุการณ์ไม่สำเร็จ")


class CameraManager:
    def __init__(self):
        self.workers = {}
        self.configs = {}
        self.agent_status = {}
        self.lock = threading.Lock()

    def load(self, app):
        path = app.config["CAMERA_CONFIG"]
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        if not Path(path).exists():
            Path(path).write_text(json.dumps([], ensure_ascii=False, indent=2), encoding="utf-8")
        configs = json.loads(Path(path).read_text(encoding="utf-8"))
        self.configs = {item["id"]: item for item in configs}
        for config in configs:
            if config.get("enabled") and config.get("mode") != "agent":
                worker = CameraWorker(config)
                worker.app = app
                worker.start()
                self.workers[config["id"]] = worker

    def update_agent_status(self, camera_id, status):
        if camera_id not in self.configs or self.configs[camera_id].get("mode") != "agent":
            return False
        with self.lock:
            current = dict(self.agent_status.get(camera_id, {}))
            current.update(status)
            self.agent_status[camera_id] = current
        return True

    def status(self):
        output = []
        now = datetime.now(timezone.utc)
        for camera_id, config in self.configs.items():
            worker = self.workers.get(camera_id)
            if worker:
                state = dict(worker.status)
            elif config.get("mode") == "agent":
                state = dict(self.agent_status.get(camera_id, {
                    "online": False, "fps": 0, "last_frame": None,
                    "last_heartbeat": None, "reconnects": 0,
                    "message": "รอการเชื่อมต่อ Camera Agent",
                }))
                last_heartbeat = state.get("last_heartbeat")
                if state.get("online"):
                    if not last_heartbeat:
                        state.update(online=False, message="ยังไม่ได้รับ Heartbeat จาก Camera Agent")
                    else:
                        try:
                            last_seen = datetime.fromisoformat(last_heartbeat)
                            if last_seen.tzinfo is None:
                                last_seen = last_seen.replace(tzinfo=timezone.utc)
                            if (now - last_seen).total_seconds() > 20:
                                state.update(online=False, message="Camera Agent ขาดการติดต่อ")
                        except (TypeError, ValueError):
                            state.update(online=False, message="เวลา Heartbeat ไม่ถูกต้อง")
            else:
                state = {"online": False, "fps": 0, "last_frame": None,
                         "reconnects": 0, "message": "ปิดใช้งาน"}
            output.append({"id": camera_id, **state, "name": config.get("name"), "location": config.get("location")})
        return output

    def get(self, camera_id):
        return self.workers.get(camera_id)


camera_manager = CameraManager()
