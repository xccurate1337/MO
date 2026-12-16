import os
import uuid
from typing import Optional
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse
from pydantic import BaseModel

from .config import UPLOADS_DIR, OUTPUTS_DIR
from .face_validator import FaceValidator
from .avatar_tts_service import AvatarTTSService
from .job_queue import job_queue
from .avatar_pipeline import avatar_pipeline
from .model_health_monitor import health_monitor

router = APIRouter(prefix="/api/avatar", tags=["avatar"])
face_validator = FaceValidator()
tts_service = AvatarTTSService()

class ConfigPayload(BaseModel):
    remote_gpu_url: Optional[str] = ""

@router.get("/status")
def get_avatar_status(refresh: bool = False):
    return health_monitor.get_full_status(force_refresh=refresh)

@router.post("/config")
def update_avatar_config(payload: ConfigPayload):
    url = (payload.remote_gpu_url or "").strip()
    health_monitor.update_remote_url(url)
    avatar_pipeline.set_remote_gpu_url(url)
    return {
        "status": "success",
        "remote_gpu_url": url,
        "health": health_monitor.get_full_status(force_refresh=True),
    }

@router.get("/voices")
def get_available_voices():
    clean_names = {
        "jarvis": ("Мужской голос", "Мужской голос ассистента"),
        "titan_quest": ("Женский голос", "Женский дикторский голос"),
    }
    voices = tts_service.get_voices()
    if isinstance(voices, list):
        for v in voices:
            if isinstance(v, dict) and v.get("id") in clean_names:
                v["name"], v["description"] = clean_names[v["id"]]
    return voices

@router.post("/check-image")
async def check_uploaded_image(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="Файл не указан")

    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in [".jpg", ".jpeg", ".png", ".webp", ".bmp"]:
        raise HTTPException(status_code=400, detail=f"Неподдерживаемый формат изображения: {ext}")

    temp_id = f"check_{uuid.uuid4().hex[:8]}{ext}"
    temp_path = os.path.join(UPLOADS_DIR, temp_id)

    try:
        with open(temp_path, "wb") as f:
            content = await file.read()
            f.write(content)

        val_result = face_validator.validate_image(temp_path)
        val_result["filename"] = file.filename
        val_result["file_size_kb"] = round(len(content) / 1024, 1)
        val_result["temp_path"] = temp_path
        return val_result

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка проверки изображения: {e}")

@router.post("/generate")
async def create_avatar_generation(
    image: UploadFile = File(...),
    text: str = Form(...),
    voice: str = Form("jarvis"),
    prompt: Optional[str] = Form(None),
):
    clean_text = text.strip()
    if not clean_text:
        raise HTTPException(status_code=400, detail="Текст для озвучки аватара не может быть пустым.")

    if len(clean_text) > 1000:
        raise HTTPException(status_code=400, detail="Длина текста превышает лимит (1000 символов).")

    ext = os.path.splitext(image.filename)[1].lower() if image.filename else ".jpg"
    if ext not in [".jpg", ".jpeg", ".png", ".webp"]:
        ext = ".jpg"

    job_id = str(uuid.uuid4())
    saved_img_name = f"{job_id}{ext}"
    saved_img_path = os.path.join(UPLOADS_DIR, saved_img_name)

    content = await image.read()
    with open(saved_img_path, "wb") as f:
        f.write(content)

    job = job_queue.create_job(
        image_path=saved_img_path,
        text=clean_text,
        voice=voice,
        prompt=prompt,
    )
    job.job_id = job_id
    job_queue._jobs[job_id] = job

    avatar_pipeline.submit_job(job)

    return {
        "status": "queued",
        "job_id": job.job_id,
        "created_at": job.created_at,
        "message": "Задание на создание аватара успешно создано и запущено",
    }

@router.get("/jobs/{job_id}")
def get_job_status(job_id: str):
    job = job_queue.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Задание не найдено")
    return job.to_dict()

@router.post("/jobs/{job_id}/cancel")
def cancel_job_execution(job_id: str):
    success = job_queue.cancel_job(job_id)
    if not success:
        job = job_queue.get_job(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Задание не найдено")
        return {"status": "cannot_cancel", "current_status": job.status, "message": "Задание уже завершено или не может быть отменено"}
    return {"status": "cancelled", "job_id": job_id, "message": "Задание успешно отменено"}

@router.get("/jobs/{job_id}/video")
def get_avatar_video(job_id: str, download: bool = False):
    video_path = os.path.join(OUTPUTS_DIR, f"{job_id}.mp4")
    job = job_queue.get_job(job_id)
    if job and job.result_video_path and os.path.isfile(job.result_video_path):
        video_path = job.result_video_path

    if not os.path.isfile(video_path):
        raise HTTPException(status_code=404, detail="Видеофайл аватара не найден или еще не сгенерирован")

    filename = f"avatar_{job_id[:8]}.mp4"
    headers = {
        "Accept-Ranges": "bytes",
        "Content-Disposition": f'{"attachment" if download else "inline"}; filename="{filename}"'
    }

    return FileResponse(
        video_path,
        media_type="video/mp4",
        filename=filename,
        headers=headers
    )

@router.get("/history")
def get_avatar_history(limit: int = 20):
    return job_queue.list_jobs(limit=limit)
