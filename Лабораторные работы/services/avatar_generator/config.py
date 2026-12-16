import os
import torch
import imageio_ffmpeg

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(BASE_DIR, "..", ".."))

DATA_DIR = os.path.join(PROJECT_ROOT, "data", "avatar_data")
OUTPUTS_DIR = os.path.join(DATA_DIR, "outputs")
UPLOADS_DIR = os.path.join(DATA_DIR, "uploads")
TEMP_DIR = os.path.join(DATA_DIR, "temp")
WEIGHTS_DIR = os.path.join(PROJECT_ROOT, "weights", "avatar_models")

for d in [DATA_DIR, OUTPUTS_DIR, UPLOADS_DIR, TEMP_DIR, WEIGHTS_DIR]:
    os.makedirs(d, exist_ok=True)

LTX_VIDEO_VERSION = "0.9.1"
LTX_VIDEO_MODEL_ID = "Lightricks/LTX-Video"
LTX_VIDEO_WEIGHTS_DIR = os.path.join(WEIGHTS_DIR, "ltx_video")
LTX_VIDEO_CHECKPOINT = os.path.join(LTX_VIDEO_WEIGHTS_DIR, f"ltx-video-2b-v{LTX_VIDEO_VERSION}.safetensors")

LATENTSYNC_VERSION = "1.0.0"
LATENTSYNC_MODEL_ID = "ByteDance/LatentSync"
LATENTSYNC_WEIGHTS_DIR = os.path.join(WEIGHTS_DIR, "latentsync")
LATENTSYNC_CHECKPOINT = os.path.join(LATENTSYNC_WEIGHTS_DIR, "latentsync_unet.pt")

TTS_SERVICE_URL = os.getenv("TTS_SERVICE_URL", "http://127.0.0.1:8000")

REMOTE_GPU_WORKER_URL = os.getenv("AVATAR_GPU_WORKER_URL", "")

FFMPEG_EXE = imageio_ffmpeg.get_ffmpeg_exe()

def detect_hardware():
    has_cuda = torch.cuda.is_available()
    device_name = "CPU"
    vram_gb = 0.0
    if has_cuda:
        try:
            device_name = torch.cuda.get_device_name(0)
            vram_gb = round(torch.cuda.get_device_properties(0).total_memory / (1024 ** 3), 2)
        except Exception:
            pass
    else:
        device_name = "AMD Ryzen / x86_64 CPU (No CUDA)"
    
    local_ltx_capable = has_cuda and (vram_gb >= 11.5)
    local_latentsync_capable = has_cuda and (vram_gb >= 7.5)

    return {
        "has_cuda": has_cuda,
        "device_name": device_name,
        "vram_gb": vram_gb,
        "local_ltx_capable": local_ltx_capable,
        "local_latentsync_capable": local_latentsync_capable,
    }

HARDWARE_INFO = detect_hardware()
