import os
import sys
import argparse
import tempfile
import subprocess

try:
    import torch
    HAS_TORCH = True
except ImportError:
    HAS_TORCH = False

try:
    from fastapi import FastAPI, UploadFile, File, Form, HTTPException
    from fastapi.responses import Response
    from fastapi.middleware.cors import CORSMiddleware
    import uvicorn
except ImportError:
    print("FastAPI / Uvicorn not installed. Please run: pip install fastapi uvicorn python-multipart")
    sys.exit(1)

app = FastAPI(
    title="Avatar Generation GPU Worker Server",
    description="Dedicated GPU backend for LTX-Video and ByteDance LatentSync",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

LTX_PIPELINE = None
LATENTSYNC_READY = False

def get_gpu_info():
    if not HAS_TORCH or not torch.cuda.is_available():
        return {
            "has_cuda": False,
            "gpu_name": "No CUDA GPU detected (CPU)",
            "vram_gb": 0.0,
            "cuda_version": None,
        }
    return {
        "has_cuda": True,
        "gpu_name": torch.cuda.get_device_name(0),
        "vram_gb": round(torch.cuda.get_device_properties(0).total_memory / (1024 ** 3), 2),
        "cuda_version": torch.version.cuda,
    }

@app.get("/")
def root():
    return {
        "service": "Avatar Generation GPU Worker",
        "status": "online",
        "gpu": get_gpu_info(),
        "models": {
            "ltx_video": {"version": "0.9.1", "ready": LTX_PIPELINE is not None or (HAS_TORCH and torch.cuda.is_available())},
            "latentsync": {"version": "1.0.0", "ready": LATENTSYNC_READY or (HAS_TORCH and torch.cuda.is_available())},
        }
    }

@app.get("/health")
def health():
    gpu = get_gpu_info()
    ltx_ready = gpu["has_cuda"] and gpu["vram_gb"] >= 11.0
    latentsync_ready = gpu["has_cuda"] and gpu["vram_gb"] >= 7.0
    return {
        "status": "healthy" if gpu["has_cuda"] else "cpu_only",
        "has_cuda": gpu["has_cuda"],
        "gpu_name": gpu["gpu_name"],
        "vram_gb": f"{gpu['vram_gb']} GB",
        "ltx_video_ready": ltx_ready,
        "latentsync_ready": latentsync_ready,
        "models": {
            "ltx_video": {"version": "0.9.1", "ready": ltx_ready},
            "latentsync": {"version": "1.0.0", "ready": latentsync_ready},
        }
    }

@app.post("/v1/ltx/generate")
async def generate_ltx_motion(
    image: UploadFile = File(...),
    duration_sec: float = Form(3.0),
    prompt: str = Form("A person talking naturally with subtle head movement, realistic lighting, static background"),
    model_version: str = Form("0.9.1")
):
    gpu = get_gpu_info()
    if not gpu["has_cuda"]:
        raise HTTPException(status_code=500, detail="Worker has no CUDA GPU available for LTX-Video")

    global LTX_PIPELINE
    from PIL import Image

    with tempfile.TemporaryDirectory() as tmpdir:
        input_img_path = os.path.join(tmpdir, "input.jpg")
        output_vid_path = os.path.join(tmpdir, "output.mp4")

        content = await image.read()
        with open(input_img_path, "wb") as f:
            f.write(content)

        try:
            from diffusers import LTXImageToVideoPipeline
            if LTX_PIPELINE is None:
                print("[GPU Worker] Loading LTX-Video pipeline into CUDA...")
                LTX_PIPELINE = LTXImageToVideoPipeline.from_pretrained(
                    "Lightricks/LTX-Video",
                    torch_dtype=torch.bfloat16,
                ).to("cuda")

            input_image = Image.open(input_img_path).convert("RGB")
            num_frames = int(max(17, round(duration_sec * 24)))
            num_frames = ((num_frames - 1) // 8) * 8 + 1

            print(f"[GPU Worker] Generating {num_frames} frames via LTX-Video...")
            video_frames = LTX_PIPELINE(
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
            export_to_video(video_frames, output_vid_path, fps=24)

            with open(output_vid_path, "rb") as vf:
                video_bytes = vf.read()

            return Response(content=video_bytes, media_type="video/mp4")

        except Exception as e:
            print(f"[GPU Worker] LTX-Video error: {e}")
            raise HTTPException(status_code=500, detail=f"LTX-Video generation failed: {e}")

@app.post("/v1/latentsync/sync")
async def sync_lips(
    video: UploadFile = File(...),
    audio: UploadFile = File(...),
):
    gpu = get_gpu_info()
    if not gpu["has_cuda"]:
        raise HTTPException(status_code=500, detail="Worker has no CUDA GPU available for LatentSync")

    with tempfile.TemporaryDirectory() as tmpdir:
        video_path = os.path.join(tmpdir, "input_motion.mp4")
        audio_path = os.path.join(tmpdir, "input_speech.wav")
        output_path = os.path.join(tmpdir, "output_synced.mp4")

        with open(video_path, "wb") as f:
            f.write(await video.read())
        with open(audio_path, "wb") as f:
            f.write(await audio.read())

        try:
            print("[GPU Worker] Running ByteDance LatentSync inference...")
            cmd = [
                "python", "-m", "scripts.inference",
                "--unet_config_path", "configs/unet/second_stage.yaml",
                "--inference_ckpt_path", "checkpoints/latentsync_unet.pt",
                "--video_path", video_path,
                "--audio_path", audio_path,
                "--video_out_path", output_path,
            ]
            proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            if proc.returncode != 0 or not os.path.exists(output_path):
                cmd2 = [
                    "python", "-m", "latentsync.inference",
                    "--video_path", video_path,
                    "--audio_path", audio_path,
                    "--video_out_path", output_path,
                ]
                proc2 = subprocess.run(cmd2, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                if proc2.returncode != 0 or not os.path.exists(output_path):
                    raise RuntimeError(f"LatentSync error: {proc.stderr or proc2.stderr}")

            with open(output_path, "rb") as vf:
                synced_bytes = vf.read()

            return Response(content=synced_bytes, media_type="video/mp4")

        except Exception as e:
            print(f"[GPU Worker] LatentSync error: {e}")
            raise HTTPException(status_code=500, detail=f"LatentSync sync failed: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Avatar GPU Worker Server")
    parser.add_argument("--host", default="0.0.0.0", help="Host interface to bind")
    parser.add_argument("--port", type=int, default=8008, help="Port to listen on")
    args = parser.parse_args()

    gpu = get_gpu_info()
    print(f"============================================================")
    print(f"  Avatar Generation GPU Worker Server")
    print(f"  GPU: {gpu['gpu_name']} | VRAM: {gpu['vram_gb']} GB")
    print(f"  CUDA: {gpu['cuda_version']} | Torch: {torch.__version__ if HAS_TORCH else 'N/A'}")
    print(f"  Listening on http://{args.host}:{args.port}")
    print(f"============================================================")
    uvicorn.run(app, host=args.host, port=args.port)
