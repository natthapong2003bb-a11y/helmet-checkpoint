import os, logging
log = logging.getLogger("detector")

class HelmetDetector:
    def __init__(self):
        self.model = None
        self.error = "ยังไม่ได้โหลดโมเดล"
        self.confidence = 0.35
        path = os.getenv("MODEL_PATH", "data/model/best.pt")
        try:
            if os.path.exists(path):
                from ultralytics import YOLO
                self.model = YOLO(path)
                self.error = ""
            else:
                self.error = f"ไม่พบไฟล์โมเดล: {path}"
        except Exception as exc:
            self.error = f"โหลดโมเดลไม่สำเร็จ: {exc}"
            log.exception(self.error)

    def detect(self, frame):
        if self.model is None: return []
        try:
            output = self.model.track(frame, persist=True, conf=self.confidence, verbose=False)[0]
            names = output.names
            detections = []
            for box in output.boxes:
                cls_id = int(box.cls[0])
                name = str(names[cls_id]).lower()
                if name not in ("motorcycle", "helmet", "no_helmet"): continue
                xyxy = [int(v) for v in box.xyxy[0].tolist()]
                track_id = int(box.id[0]) if box.id is not None else None
                detections.append({"class_name":name,"confidence":float(box.conf[0]),"box":xyxy,"track_id":track_id})
            return detections
        except Exception:
            log.exception("ประมวลผลภาพไม่สำเร็จ")
            return []
