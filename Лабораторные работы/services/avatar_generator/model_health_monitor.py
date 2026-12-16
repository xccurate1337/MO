import time
import requests
from typing import Dict, Any
from .config import HARDWARE_INFO, REMOTE_GPU_WORKER_URL
from .ltx_video_service import LTXVideoService
from .latentsync_service import LatentSyncService
from .avatar_tts_service import AvatarTTSService

class ModelHealthMonitor:
    def __init__(self, remote_gpu_url: str = None):
        self.remote_url = remote_gpu_url or REMOTE_GPU_WORKER_URL
        self.ltx_service = LTXVideoService(self.remote_url)
        self.latentsync_service = LatentSyncService(self.remote_url)
        self.tts_service = AvatarTTSService()
        self._cached_status = None
        self._cache_time = 0.0

    def update_remote_url(self, url: str):
        self.remote_url = url.rstrip("/") if url else ""
        self.ltx_service.set_remote_url(self.remote_url)
        self.latentsync_service.set_remote_url(self.remote_url)
        self._cached_status = None

    def get_full_status(self, force_refresh: bool = False) -> Dict[str, Any]:
        now = time.time()
        if not force_refresh and self._cached_status and (now - self._cache_time < 3.0):
            return self._cached_status

        ltx_status = self.ltx_service.get_status()

        latentsync_status = self.latentsync_service.get_status()

        tts_status = self.tts_service.get_status()

        remote_info = {
            "configured": bool(self.remote_url),
            "url": self.remote_url,
            "connected": False,
            "latency_ms": None,
        }
        if self.remote_url:
            t0 = time.time()
            try:
                r = requests.get(f"{self.remote_url}/health", timeout=2)
                if r.status_code == 200:
                    remote_info["connected"] = True
                    remote_info["latency_ms"] = round((time.time() - t0) * 1000, 1)
                    remote_info["details"] = r.json()
            except Exception as e:
                remote_info["error"] = str(e)

        result = {
            "timestamp": now,
            "hardware": HARDWARE_INFO,
            "ltx_video": ltx_status,
            "latentsync": latentsync_status,
            "tts": tts_status,
            "remote_worker": remote_info,
            "can_generate": (ltx_status.get("ready", False) and latentsync_status.get("ready", False) and tts_status.get("online", False)),
        }

        self._cached_status = result
        self._cache_time = now
        return result


health_monitor = ModelHealthMonitor()
