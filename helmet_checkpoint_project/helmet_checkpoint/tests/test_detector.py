from pathlib import Path

from app.config import Config
from app.detector.detector import HelmetDetector


def test_missing_model_is_reported_without_crashing(tmp_path):
    detector = HelmetDetector(tmp_path / "missing.pt")

    assert detector.model is None
    assert "ไม่พบไฟล์โมเดล" in detector.error
    assert detector.detect(None) == []


def test_class_name_normalization():
    assert HelmetDetector.normalize_class_name("No Helmet") == "no_helmet"
    assert HelmetDetector.normalize_class_name("no-helmet") == "no_helmet"
    assert HelmetDetector.normalize_class_name("with_helmet") == "helmet"
    assert HelmetDetector.normalize_class_name("helmet") == "helmet"


def test_bundled_model_file_is_present():
    model_path = Path(Config.MODEL_PATH)
    assert model_path.is_file(), f"Model file is missing: {model_path}"
    assert model_path.stat().st_size > 1_000_000
