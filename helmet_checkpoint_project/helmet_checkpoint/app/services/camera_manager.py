import cv2, json, time, threading, logging, os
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
        if self.thread and self.thread.is_alive(): return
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
                if not cap.isOpened(): raise RuntimeError("เปิดแหล่งภาพไม่ได้")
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
                    fps = 1 / max(now-last, .001); last = now
                    with self.lock: self.frame = annotated
                    self.status.update(online=True, fps=round(fps, 1), last_frame=datetime.now(timezone.utc).isoformat(), message="กำลังตรวจจับ")
                    self.save_events(frame, results)
            except Exception as exc:
                log.exception("กล้อง %s: %s", self.config["id"], exc)
                self.status.update(online=False, message=str(exc)[:180], reconnects=self.status["reconnects"]+1)
                publish({"type":"camera_status","camera_id":self.config["id"],"status":self.status})
                self.stop_event.wait(delay)
                delay = min(delay*2, 30)
            finally:
                if cap: cap.release()
        self.status.update(online=False, message="ปิดการทำงาน")

    def save_events(self, frame, results):
        # การบันทึกหลักฐานใช้ cooldown ต่อกล้องและคลาสในรุ่นเริ่มต้น
        for item in results:
            if item["class_name"] != "no_helmet": continue
            key = item.get("track_id") or item["class_name"]
            now = time.time()
            if now - self.last_saved.get(key, 0) < float(self.config.get("cooldown", 8)): continue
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
                    db.session.add(row); db.session.commit()
                    publish({"type":"detection","id":row.id,"camera_id":row.camera_id,"camera_name":row.camera_name,
                             "class_name":row.class_name,"confidence":row.confidence,"occurred_at":row.occurred_at.isoformat(),
                             "image":f"/api/history/{row.id}/thumbnail"})
            except Exception:
                log.exception("บันทึกเหตุการณ์ไม่สำเร็จ")

def app_context():
    from flask import current_app
    return current_app.app_context()

class CameraManager:
    def __init__(self): self.workers = {}; self.lock = threading.Lock()
    def load(self, app):
        path = app.config["CAMERA_CONFIG"]
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        if not Path(path).exists():
            Path(path).write_text(json.dumps([{"id":f"CAM_0{i}","name":f"กล้อง {i}","location":"ยังไม่ระบุ","source":i-1,"enabled":False,"cooldown":8} for i in range(1,5)],ensure_ascii=False,indent=2),encoding="utf-8")
        configs = json.loads(Path(path).read_text(encoding="utf-8"))
        for c in configs:
            if c.get("enabled"):
                worker = CameraWorker(c)
                # worker ใช้ app context ทุกครั้งที่บันทึก DB
                worker.app = app
                worker.start()
                self.workers[c["id"]] = worker
    def status(self):
        return [{"id":k, **w.status, "name":w.config.get("name"), "location":w.config.get("location")} for k,w in self.workers.items()]
    def get(self, camera_id): return self.workers.get(camera_id)

camera_manager = CameraManager()
