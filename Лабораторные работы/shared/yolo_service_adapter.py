import os
import sys
import io
import base64
from typing import Optional, List, Dict, Any
import requests

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(CURRENT_DIR, ".."))
YOLO_WORLD_DIR = os.path.join(PROJECT_ROOT, "services", "yolo_world")

for p in [PROJECT_ROOT, YOLO_WORLD_DIR, CURRENT_DIR]:
    if os.path.exists(p) and p not in sys.path:
        sys.path.insert(0, p)

try:
    from services.yolo_world.yolo_world_service import get_yolo_world_service, YoloWorldService
except ImportError:
    from yolo_world_service import get_yolo_world_service, YoloWorldService

SHARED_SERVICE_URL = os.environ.get("YOLO_WORLD_URL", "http://127.0.0.1:8085")


class YoloServiceAdapter:
    def __init__(self, *args, **kwargs):
        self.model_name = "yolov8s-worldv2.pt"
        self._shared_svc: Optional[YoloWorldService] = None

    def _get_local_service(self) -> YoloWorldService:
        if self._shared_svc is None:
            self._shared_svc = get_yolo_world_service()
        return self._shared_svc

    @property
    def is_loaded(self) -> bool:
        try:
            r = requests.get(f"{SHARED_SERVICE_URL}/api/yolo-world/status", timeout=0.6)
            if r.status_code == 200 and r.json().get("loaded"):
                return True
        except Exception:
            pass
        return self._get_local_service().is_loaded

    @property
    def device(self) -> str:
        try:
            r = requests.get(f"{SHARED_SERVICE_URL}/api/yolo-world/status", timeout=0.6)
            if r.status_code == 200:
                return r.json().get("device", "cpu")
        except Exception:
            pass
        return self._get_local_service().device

    @property
    def error_message(self) -> Optional[str]:
        try:
            r = requests.get(f"{SHARED_SERVICE_URL}/api/yolo-world/status", timeout=0.6)
            if r.status_code == 200:
                return r.json().get("error")
        except Exception:
            pass
        return self._get_local_service().load_error

    @property
    def classes_map(self) -> Dict[int, str]:
        return {i: f"open_vocab_{i}" for i in range(80)}

    @property
    def classes(self) -> List[str]:
        return [f"open_vocab_{i}" for i in range(80)]

    def get_status(self) -> Dict[str, Any]:
        return {
            "model_name": self.model_name,
            "is_loaded": self.is_loaded,
            "device": self.device,
            "cuda_available": False,
            "classes_count": 80,
            "error": self.error_message,
            "type": "YOLO-World v2 (Open-Vocabulary)",
        }

    def detect(
        self,
        image_input: Any,
        conf_threshold: float = 0.20,
        classes: Optional[List[int]] = None,
        query: Optional[str] = None,
        mode: str = "detect"
    ) -> Dict[str, Any]:
        if isinstance(image_input, (bytes, bytearray)):
            img_bytes = bytes(image_input)
        elif isinstance(image_input, str):
            with open(image_input, "rb") as f:
                img_bytes = f.read()
        elif hasattr(image_input, "save"):
            buf = io.BytesIO()
            image_input.save(buf, format="JPEG")
            img_bytes = buf.getvalue()
        else:
            img_bytes = bytes(image_input)

        try:
            files = {"file": ("image.jpg", img_bytes, "image/jpeg")}
            data = {"conf_threshold": conf_threshold}
            if query:
                data["query"] = query
            resp = requests.post(f"{SHARED_SERVICE_URL}/api/yolo-world/detect", files=files, data=data, timeout=30)
            if resp.status_code == 200:
                data = resp.json()
                annotated_b64 = data.pop("annotated_base64", None)
                if annotated_b64:
                    data["annotated_bytes"] = base64.b64decode(annotated_b64)
                return data
        except Exception:
            pass

        svc = self._get_local_service()
        return svc.detect(img_bytes, conf_threshold=conf_threshold, query=query)

    def answer_query(self, prompt: str, detect_result: Dict[str, Any]) -> str:
        return detect_result.get("summary_ru", "Обнаружение завершено.")


YOLOService = YoloServiceAdapter
yolo_service = YoloServiceAdapter()
