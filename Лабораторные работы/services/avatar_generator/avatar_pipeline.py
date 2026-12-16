import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from .config import OUTPUTS_DIR, TEMP_DIR, FFMPEG_EXE
from .job_queue import AvatarJob, job_queue
from .face_validator import FaceValidator
from .avatar_tts_service import AvatarTTSService
from .ltx_video_service import LTXVideoService
from .latentsync_service import LatentSyncService


class AvatarPipeline:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance.executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="avatar_worker")
            cls._instance.face_validator = FaceValidator()
            cls._instance.tts_service = AvatarTTSService()
            cls._instance.ltx_service = LTXVideoService()
            cls._instance.latentsync_service = LatentSyncService()
        return cls._instance

    def set_remote_gpu_url(self, url: str):
        self.ltx_service.set_remote_url(url)
        self.latentsync_service.set_remote_url(url)

    def submit_job(self, job: AvatarJob):
        self.executor.submit(self._execute_pipeline, job)

    @staticmethod
    def _abort_if_cancelled(job: AvatarJob) -> bool:
        if not job.cancel_requested:
            return False
        job.mark_cancelled()
        job_queue.update_job_and_persist(job.job_id)
        return True

    @staticmethod
    def _stage_callback(job: AvatarJob, prefix: str):
        def callback(msg, progress):
            job.stage_name = f"{prefix}: {msg}"
            job.progress = progress
            job.add_log(msg)
            job_queue.update_job_and_persist(job.job_id)
        return callback

    @staticmethod
    def _mux_final_video(video_path: str, audio_path: str, output_path: str):
        base_args = [FFMPEG_EXE, "-y", "-i", video_path, "-i", audio_path]
        audio_args = ["-c:a", "aac", "-b:a", "192k", "-shortest", output_path]
        res = subprocess.run(base_args + ["-c:v", "copy"] + audio_args, capture_output=True, text=True)
        if res.returncode != 0:
            res2 = subprocess.run(
                base_args + ["-c:v", "libx264", "-pix_fmt", "yuv420p"] + audio_args,
                capture_output=True,
                text=True,
            )
            if res2.returncode != 0:
                raise RuntimeError(f"FFmpeg ошибка кодирования: {res2.stderr}")

    def _execute_pipeline(self, job: AvatarJob):
        job.status = "running"
        try:
            if self._abort_if_cancelled(job):
                return

            job.set_stage(1, "Проверка и подготовка фото лица (OpenCV)", 10)
            val_result = self.face_validator.validate_image(job.image_path)
            if not val_result["valid"]:
                job.mark_failed(val_result.get("error", "Лицо на фотографии не обнаружено"))
                job_queue.update_job_and_persist(job.job_id)
                return

            aligned_image_path = os.path.join(TEMP_DIR, f"{job.job_id}_aligned.jpg")
            self.face_validator.prepare_avatar_frame(job.image_path, aligned_image_path, target_size=(512, 512))
            job.add_log("Фото лица успешно отцентрировано и подготовка кадра 512x512 завершена.")

            if self._abort_if_cancelled(job):
                return

            job.set_stage(2, "Синтез речи (F5-TTS Voice Server)", 25)
            tts_audio_path = os.path.join(TEMP_DIR, f"{job.job_id}_voice.wav")
            audio_info = self.tts_service.synthesize_speech(
                text=job.text,
                voice=job.voice,
                speed=1.0,
                output_path=tts_audio_path,
            )
            job.audio_path = audio_info["audio_path"]
            job.audio_duration = audio_info["duration_sec"]
            job.add_log(f"Синтезирована речь: {job.audio_duration:.2f} сек. Голос: {job.voice}")

            if self._abort_if_cancelled(job):
                return

            job.set_stage(3, "Генерация мимики лица (LTX-Video v0.9.1)", 45)
            motion_video_path = os.path.join(TEMP_DIR, f"{job.job_id}_motion.mp4")
            self.ltx_service.generate_head_motion(
                image_path=aligned_image_path,
                duration_sec=job.audio_duration,
                prompt=job.prompt,
                output_path=motion_video_path,
                job_callback=self._stage_callback(job, "LTX-Video"),
            )
            job.motion_video_path = motion_video_path
            job.add_log("Базовое видео мимики успешно сгенерировано LTX-Video.")

            if self._abort_if_cancelled(job):
                return

            job.set_stage(4, "Синхронизация губ (ByteDance LatentSync)", 75)
            synced_video_path = os.path.join(TEMP_DIR, f"{job.job_id}_synced.mp4")
            self.latentsync_service.sync_lips(
                video_path=motion_video_path,
                audio_path=job.audio_path,
                output_path=synced_video_path,
                job_callback=self._stage_callback(job, "LatentSync"),
            )
            job.add_log("Лип-синк успешно применен с помощью ByteDance LatentSync.")

            if self._abort_if_cancelled(job):
                return

            job.set_stage(5, "Сведение аудио и видео (FFmpeg MP4)", 92)
            final_video_path = os.path.join(OUTPUTS_DIR, f"{job.job_id}.mp4")
            job.add_log("Финальный рендеринг MP4...")
            self._mux_final_video(synced_video_path, job.audio_path, final_video_path)

            if not os.path.exists(final_video_path) or os.path.getsize(final_video_path) == 0:
                raise RuntimeError("Результирующий MP4 видеофайл не был создан")

            job.mark_completed(final_video_path, job.audio_duration)
            job_queue.update_job_and_persist(job.job_id)

        except Exception as e:
            if job.cancel_requested:
                job.mark_cancelled()
            else:
                job.mark_failed(str(e))
            job_queue.update_job_and_persist(job.job_id)


avatar_pipeline = AvatarPipeline()
