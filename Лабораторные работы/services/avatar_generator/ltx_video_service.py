import os
import requests
from typing import Dict, Any, Optional
from .config import (
    LTX_VIDEO_VERSION,
    LTX_VIDEO_MODEL_ID,
    LTX_VIDEO_CHECKPOINT,
    LTX_VIDEO_WEIGHTS_DIR,
    HARDWARE_INFO,
    REMOTE_GPU_WORKER_URL,
)

class LTXVideoService:
    def __init__(self, remote_url: Optional[str] = None):
        self.version = LTX_VIDEO_VERSION
        self.model_id = LTX_VIDEO_MODEL_ID
        self.weights_path = LTX_VIDEO_CHECKPOINT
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
                    ltx_ready = data.get("models", {}).get("ltx_video", {}).get("ready", False) or data.get("ltx_video_ready", False)
                    gpu_name = data.get("gpu_name", "Remote NVIDIA GPU")
                    vram_gb = data.get("vram_gb", ">=16GB")
                    if ltx_ready:
                        return {
                            "status": "active",
                            "color": "green",
                            "badge": f"GPU ({gpu_name})",
                            "version": f"LTX-Video v{self.version}",
                            "device": f"{gpu_name} ({vram_gb})",
                            "mode": "remote_gpu",
                            "remote_url": self.remote_url,
                            "ready": True,
                            "message": f"LTX-Video v{self.version} готов на удаленном GPU ({gpu_name})",
                        }
                    else:
                        return {
                            "status": "starting",
                            "color": "yellow",
                            "badge": "загрузка весов",
                            "version": f"LTX-Video v{self.version}",
                            "device": f"{gpu_name}",
                            "mode": "remote_gpu",
                            "ready": False,
                            "message": "Удаленный GPU-воркер загружает веса LTX-Video...",
                        }
            except Exception as e:
                return {
                    "status": "unavailable",
                    "color": "red",
                    "badge": "ошибка связи",
                    "version": f"LTX-Video v{self.version}",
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

        has_weights = os.path.exists(self.weights_path) or os.path.exists(LTX_VIDEO_WEIGHTS_DIR)

        if not has_cuda:
            return {
                "status": "unavailable",
                "color": "red",
                "badge": "недоступно",
                "version": f"LTX-Video v{self.version}",
                "device": f"{device_name} (без CUDA)",
                "mode": "local",
                "ready": False,
                "reason": (
                    f"LTX-Video v{self.version} (DiT ~13 GB) требует дискретную видеокарту NVIDIA с поддержкой CUDA "
                    f"(минимум 12-16 GB VRAM). На текущем ПК обнаружен CPU: {device_name}. "
                    ""
                ),
                "message": "Локальная генерация недоступна в текущей конфигурации",
            }

        if vram_gb < 11.5:
            return {
                "status": "unavailable",
                "color": "red",
                "badge": "мало VRAM",
                "version": f"LTX-Video v{self.version}",
                "device": f"{device_name} ({vram_gb} GB VRAM)",
                "mode": "local",
                "ready": False,
                "reason": f"Недостаточно видеопамяти ({vram_gb} GB). LTX-Video требует минимум 12-16 GB VRAM.",
                "message": f"Недостаточно VRAM ({vram_gb} GB)",
            }

        if not has_weights:
            return {
                "status": "not_configured",
                "color": "gray",
                "badge": "нет весов",
                "version": f"LTX-Video v{self.version}",
                "device": f"{device_name} ({vram_gb} GB)",
                "mode": "local",
                "ready": False,
                "reason": f"Файл весов не найден: {self.weights_path}",
                "message": "Веса LTX-Video не скачаны",
            }

        return {
            "status": "active",
            "color": "green",
            "badge": "online (CUDA)",
            "version": f"LTX-Video v{self.version}",
            "device": f"{device_name} ({vram_gb} GB)",
            "mode": "local",
            "ready": True,
            "message": "LTX-Video локально готов к инференсу",
        }

    def generate_head_motion(
        self,
        image_path: str,
        duration_sec: float = 3.0,
        prompt: str = "A person talking naturally with subtle head movement, realistic lighting, static background",
        output_path: str = None,
        job_callback = None,
    ) -> str:
        status = self.get_status()
        if not status["ready"]:
            raise RuntimeError(
                f"Генерация LTX-Video недоступна: {status.get('reason', status.get('message', 'Нет доступного GPU'))}"
            )

        if not output_path:
            output_path = os.path.splitext(image_path)[0] + "_ltx.mp4"
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        if status["mode"] == "remote_gpu":
            if job_callback:
                job_callback("Отправка задачи в удаленный GPU-воркер LTX-Video...", 40)
            
            with open(image_path, "rb") as img_file:
                files = {"image": (os.path.basename(image_path), img_file, "image/jpeg")}
                data = {
                    "duration_sec": str(duration_sec),
                    "prompt": prompt,
                    "model_version": self.version,
                }
                resp = requests.post(f"{self.remote_url}/v1/ltx/generate", files=files, data=data, timeout=300)
            
            if resp.status_code != 200:
                raise RuntimeError(f"Удаленный GPU LTX-Video вернул ошибку {resp.status_code}: {resp.text}")

            with open(output_path, "wb") as out_f:
                out_f.write(resp.content)
            
            return output_path

        return self._run_local_ltx(image_path, duration_sec, prompt, output_path, job_callback)

    def _run_local_ltx(self, image_path: str, duration_sec: float, prompt: str, output_path: str, job_callback) -> str:
        if job_callback:
            job_callback("Загрузка локального пайплайна LTX-Video...", 45)
        import torch
        from diffusers import LTXImageToVideoPipeline
        from PIL import Image

        if self._local_pipeline is None:
            self._local_pipeline = LTXImageToVideoPipeline.from_pretrained(
                self.model_id,
                torch_dtype=torch.bfloat16,
            ).to("cuda")

        input_image = Image.open(image_path).convert("RGB")
        num_frames = int(max(17, round(duration_sec * 24)))
        num_frames = ((num_frames - 1) // 8) * 8 + 1

        if job_callback:
            job_callback(f"Генерация {num_frames} кадров в LTX-Video (CUDA)...", 50)

        video_frames = self._local_pipeline(
            image=input_image,
            prompt=prompt,
            num_frames=num_frames,
            height=512,
            width=512,
            fps=24,
            guidance_scale=3.0,
            num_inference_steps=25,
        ).frames[0]

        from diffusers.utils import export_to_video
        export_to_video(video_frames, output_path, fps=24)
        return output_path
