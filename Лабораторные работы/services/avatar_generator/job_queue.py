import os
import json
import uuid
import threading
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
from .config import DATA_DIR

HISTORY_FILE = os.path.join(DATA_DIR, "jobs_history.json")

class AvatarJob:
    def __init__(
        self,
        job_id: str,
        image_path: str,
        text: str,
        voice: str = "jarvis",
        prompt: Optional[str] = None,
        duration: Optional[float] = None
    ):
        self.job_id = job_id
        self.image_path = image_path
        self.text = text
        self.voice = voice
        self.prompt = prompt or "high quality portrait, subtle natural head movement, realistic eye blinks"
        self.desired_duration = duration
        self.created_at = datetime.now(timezone.utc).isoformat()
        self.updated_at = self.created_at
        
        self.status = "pending"
        self.progress = 0
        self.current_stage = 0
        self.stage_name = "В очереди"
        self.cancel_requested = False
        
        self.audio_path: Optional[str] = None
        self.motion_video_path: Optional[str] = None
        self.result_video_path: Optional[str] = None
        self.audio_duration: float = 0.0
        
        self.error: Optional[str] = None
        self.logs: List[str] = []
        self.add_log("Задание создано и добавлено в очередь.")

    def add_log(self, message: str):
        timestamp = datetime.now(timezone.utc).strftime("%H:%M:%S")
        self.logs.append(f"[{timestamp}] {message}")
        self.updated_at = datetime.now(timezone.utc).isoformat()

    def set_stage(self, stage: int, name: str, progress: int):
        self.current_stage = stage
        self.stage_name = name
        self.progress = progress
        self.add_log(f"Этап {stage}/5: {name} ({progress}%)")

    def request_cancel(self):
        self.cancel_requested = True
        self.add_log("Пользователь запросил отмену генерации.")

    def mark_completed(self, video_path: str, duration: float):
        self.status = "completed"
        self.current_stage = 5
        self.stage_name = "Завершено"
        self.progress = 100
        self.result_video_path = video_path
        self.audio_duration = duration
        self.add_log(f"Генерация аватара успешно завершена! Длительность: {duration:.2f} сек.")

    def mark_failed(self, error_message: str):
        self.status = "failed"
        self.error = error_message
        self.add_log(f"ОШИБКА: {error_message}")

    def mark_cancelled(self):
        self.status = "cancelled"
        self.add_log("Задание отменено.")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "job_id": self.job_id,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "status": self.status,
            "progress": self.progress,
            "current_stage": self.current_stage,
            "stage_name": self.stage_name,
            "cancel_requested": self.cancel_requested,
            "voice": self.voice,
            "text": self.text,
            "image_path": self.image_path,
            "audio_duration": self.audio_duration,
            "has_result": bool(self.result_video_path and os.path.exists(self.result_video_path)),
            "result_video_path": self.result_video_path,
            "error": self.error,
            "logs": self.logs[-20:],
        }


class AvatarJobQueue:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(AvatarJobQueue, cls).__new__(cls)
                cls._instance._init_queue()
            return cls._instance

    def _init_queue(self):
        self._jobs: Dict[str, AvatarJob] = {}
        self._queue_lock = threading.Lock()
        self._load_history()

    def _load_history(self):
        if os.path.exists(HISTORY_FILE):
            try:
                with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                    history = json.load(f)
                    for item in history:
                        job_id = item.get("job_id")
                        if not job_id:
                            continue
                        job = AvatarJob(
                            job_id=job_id,
                            image_path=item.get("image_path", ""),
                            text=item.get("text", ""),
                            voice=item.get("voice", "jarvis"),
                        )
                        job.status = item.get("status", "completed")
                        job.progress = item.get("progress", 100)
                        job.current_stage = item.get("current_stage", 5)
                        job.stage_name = item.get("stage_name", "Завершено")
                        job.result_video_path = item.get("result_video_path")
                        job.audio_duration = item.get("audio_duration", 0.0)
                        job.error = item.get("error")
                        job.logs = item.get("logs", [])
                        job.created_at = item.get("created_at", datetime.utcnow().isoformat())
                        self._jobs[job_id] = job
            except Exception as e:
                print(f"[AvatarJobQueue] Failed to load history: {e}")

    def _save_history(self):
        try:
            saved_items = []
            for j in list(self._jobs.values())[-50:]:
                saved_items.append(j.to_dict())
            with open(HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump(saved_items, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"[AvatarJobQueue] Failed to save history: {e}")

    def create_job(
        self,
        image_path: str,
        text: str,
        voice: str = "jarvis",
        prompt: Optional[str] = None
    ) -> AvatarJob:
        with self._queue_lock:
            job_id = str(uuid.uuid4())
            job = AvatarJob(
                job_id=job_id,
                image_path=image_path,
                text=text,
                voice=voice,
                prompt=prompt
            )
            self._jobs[job_id] = job
            self._save_history()
            return job

    def get_job(self, job_id: str) -> Optional[AvatarJob]:
        with self._queue_lock:
            return self._jobs.get(job_id)

    def cancel_job(self, job_id: str) -> bool:
        with self._queue_lock:
            job = self._jobs.get(job_id)
            if not job:
                return False
            if job.status in ["completed", "failed", "cancelled"]:
                return False
            job.request_cancel()
            self._save_history()
            return True

    def list_jobs(self, limit: int = 20) -> List[Dict[str, Any]]:
        with self._queue_lock:
            jobs = list(self._jobs.values())
            jobs.sort(key=lambda x: x.created_at, reverse=True)
            return [j.to_dict() for j in jobs[:limit]]

    def update_job_and_persist(self, job_id: str):
        with self._queue_lock:
            if job_id in self._jobs:
                self._save_history()


job_queue = AvatarJobQueue()
