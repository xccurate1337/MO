import os
import requests
from typing import Dict, Any, Optional
from .config import (
    LATENTSYNC_VERSION,
    LATENTSYNC_MODEL_ID,
    LATENTSYNC_CHECKPOINT,
    LATENTSYNC_WEIGHTS_DIR,
    HARDWARE_INFO,
    REMOTE_GPU_WORKER_URL,
    FFMPEG_EXE,
)

class LatentSyncService:
    def __init__(self, remote_url: Optional[str] = None):
        self.version = LATENTSYNC_VERSION
        self.model_id = LATENTSYNC_MODEL_ID
        self.weights_path = LATENTSYNC_CHECKPOINT
        self.remote_url = (remote_url or REMOTE_GPU_WORKER_URL).rstrip("/")
        self._local_pipeline = None

    def set_remote_url(self, url: str):
        self.remote_url = url.rstrip("/") if url else ""

    def get_status(self) -> Dict[str, Any]:
        if self.remote_url:
            try:
                r = requests.get(f"{self.remote_url}/health", timeout=3)
                if r.status_code == 200:
                    data = r.json()
                    ls_ready = data.get("models", {}).get("latentsync", {}).get("ready", False) or data.get("latentsync_ready", False)
                    gpu_name = data.get("gpu_name", "Remote NVIDIA GPU")
                    vram_gb = data.get("vram_gb", ">=16GB")
                    if ls_ready:
                        return {
                            "status": "active",
                            "color": "green",
                            "badge": f"GPU ({gpu_name})",
                            "version": f"LatentSync v{self.version}",
                            "device": f"{gpu_name} ({vram_gb})",
                            "mode": "remote_gpu",
                            "remote_url": self.remote_url,
                            "ready": True,
                            "message": f"LatentSync готов на удаленном GPU ({gpu_name})",
                        }
                    else:
                        return {
                            "status": "starting",
                            "color": "yellow",
                            "badge": "загрузка весов",
                            "version": f"LatentSync v{self.version}",
                            "device": f"{gpu_name}",
                            "mode": "remote_gpu",
                            "ready": False,
                            "message": "Удаленный GPU-воркер загружает веса LatentSync...",
                        }
            except Exception as e:
                return {
                    "status": "unavailable",
                    "color": "red",
                    "badge": "ошибка связи",
                    "version": f"LatentSync v{self.version}",
                    "device": "Remote GPU (Недоступен)",
                    "mode": "remote_gpu",
                    "remote_url": self.remote_url,
                    "ready": False,
                    "reason": f"Не удалось подключиться к удаленному GPU-воркеру: {e}",
                    "message": "Удаленный GPU-воркер не отвечает по указанному адресу",
                }

        has_cuda = HARDWARE_INFO["has_cuda"]
        vram_gb = HARDWARE_INFO["vram_gb"]
        device_name = HARDWARE_INFO["device_name"]

        has_weights = os.path.exists(self.weights_path) or os.path.exists(LATENTSYNC_WEIGHTS_DIR)

        if not has_cuda:
            return {
                "status": "unavailable",
                "color": "red",
                "badge": "недоступно",
                "version": f"LatentSync v{self.version}",
                "device": f"{device_name} (без CUDA)",
                "mode": "local",
                "ready": False,
                "reason": (
                    f"LatentSync (Diffusion UNet + Whisper) требует GPU NVIDIA с поддержкой CUDA "
                    f"(минимум 8-12 GB VRAM). На текущем ПК обнаружен CPU: {device_name}. "
                    ""
                ),
                "message": "Локальная синхронизация недоступна в текущей конфигурации",
            }

        if vram_gb < 7.5:
            return {
                "status": "unavailable",
                "color": "red",
                "badge": "мало VRAM",
                "version": f"LatentSync v{self.version}",
                "device": f"{device_name} ({vram_gb} GB VRAM)",
                "mode": "local",
                "ready": False,
                "reason": f"Недостаточно видеопамяти ({vram_gb} GB). LatentSync требует минимум 8 GB VRAM.",
                "message": f"Недостаточно VRAM ({vram_gb} GB)",
            }

        if not has_weights:
            return {
                "status": "not_configured",
                "color": "gray",
                "badge": "нет весов",
                "version": f"LatentSync v{self.version}",
                "device": f"{device_name} ({vram_gb} GB)",
                "mode": "local",
                "ready": False,
                "reason": f"Файл весов не найден: {self.weights_path}",
                "message": "Веса LatentSync не скачаны",
            }

        return {
            "status": "active",
            "color": "green",
            "badge": "online (CUDA)",
            "version": f"LatentSync v{self.version}",
            "device": f"{device_name} ({vram_gb} GB)",
            "mode": "local",
            "ready": True,
            "message": "LatentSync локально готов к инференсу",
        }

    def sync_lips(
        self,
        video_path: str,
        audio_path: str,
        output_path: str = None,
        job_callback = None,
    ) -> str:
        status = self.get_status()
        if not status["ready"]:
            raise RuntimeError(
                f"Синхронизация LatentSync недоступна: {status.get('reason', status.get('message', 'Нет доступного GPU'))}"
            )

        if not output_path:
            output_path = os.path.splitext(video_path)[0] + "_synced.mp4"
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        if status["mode"] == "remote_gpu":
            if job_callback:
                job_callback("Отправка видео и аудио в удаленный GPU-воркер LatentSync...", 75)
            
            with open(video_path, "rb") as vf, open(audio_path, "rb") as af:
                files = {
                    "video": (os.path.basename(video_path), vf, "video/mp4"),
                    "audio": (os.path.basename(audio_path), af, "audio/wav"),
                }
                resp = requests.post(f"{self.remote_url}/v1/latentsync/sync", files=files, timeout=300)

            if resp.status_code != 200:
                raise RuntimeError(f"Удаленный GPU LatentSync вернул ошибку {resp.status_code}: {resp.text}")

            with open(output_path, "wb") as out_f:
                out_f.write(resp.content)

            return output_path

        return self._run_local_latentsync(video_path, audio_path, output_path, job_callback)

    def _run_local_latentsync(self, video_path: str, audio_path: str, output_path: str, job_callback) -> str:
        if job_callback:
            job_callback("Инициализация локального LatentSync UNet (CUDA)...", 75)
        
        import subprocess
        cmd = [
            "python", "-m", "latentsync.inference",
            "--unet_config_path", "configs/unet/second_stage.yaml",
            "--inference_ckpt_path", self.weights_path,
            "--video_path", video_path,
            "--audio_path", audio_path,
            "--video_out_path", output_path,
        ]
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"Сбой выполнения LatentSync: {proc.stderr}")
        return output_path
