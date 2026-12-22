import logging
import os
from pathlib import Path

from ..config import Config

log = logging.getLogger("detector")


class HelmetDetector:
    def __init__(self, model_path=None):
        self.model = None
        self.error = "ยังไม่ได้โหลดโมเดล"
        self.confidence = float(os.getenv("DETECTION_CONFIDENCE", "0.35"))
        self.model_path = Path(model_path or os.getenv("MODEL_PATH", Config.MODEL_PATH)).expanduser().resolve()

        try:
            if not self.model_path.is_file():
                self.error = f"ไม่พบไฟล์โมเดล: {self.model_path}"
                log.error(self.error)
                return

            from ultralytics import YOLO
            self.model = YOLO(str(self.model_path))
            self.error = ""
            log.info("โหลดโมเดลตรวจจับสำเร็จ: %s", self.model_path)
        except Exception as exc:
            self.error = f"โหลดโมเดลไม่สำเร็จ: {exc}"
            log.exception(self.error)

    @staticmethod
    def normalize_class_name(value):
        name = str(value).strip().lower().replace("-", "_").replace(" ", "_")
        aliases = {
            "nohelmet": "no_helmet",
            "without_helmet": "no_helmet",
            "no_helmet": "no_helmet",
            "with_helmet": "helmet",
        }
        return aliases.get(name, name)

    def detect(self, frame):
        if self.model is None:
            return []

        try:
            output = self.model.track(
                frame,
                persist=True,
                conf=self.confidence,
                verbose=False,
            )[0]
            names = output.names
            detections = []

            for box in output.boxes:
                cls_id = int(box.cls[0])
                name = self.normalize_class_name(names[cls_id])
                if name not in ("motorcycle", "helmet", "no_helmet"):
                    continue

                xyxy = [int(value) for value in box.xyxy[0].tolist()]
                track_id = int(box.id[0]) if box.id is not None else None
                detections.append({
                    "class_name": name,
                    "confidence": float(box.conf[0]),
                    "box": xyxy,
                    "track_id": track_id,
                })

            return detections
        except Exception:
            log.exception("ประมวลผลภาพไม่สำเร็จ")
            return []
