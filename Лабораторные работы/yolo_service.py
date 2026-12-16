import os
import sys

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = CURRENT_DIR if os.path.isdir(os.path.join(CURRENT_DIR, "shared")) else os.path.abspath(os.path.join(CURRENT_DIR, "..", ".."))

for p in [PROJECT_ROOT, os.path.join(PROJECT_ROOT, "shared"), os.path.join(PROJECT_ROOT, "services", "yolo_world")]:
    if os.path.exists(p) and p not in sys.path:
        sys.path.insert(0, p)

from shared.yolo_service_adapter import YoloServiceAdapter, YOLOService, yolo_service

__all__ = ["YoloServiceAdapter", "YOLOService", "yolo_service"]
