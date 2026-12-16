import os
import requests
import wave
from typing import Dict, Any, List
from .config import TTS_SERVICE_URL, TEMP_DIR

class AvatarTTSService:
    def __init__(self, tts_url: str = TTS_SERVICE_URL):
        self.tts_url = tts_url.rstrip("/")

    def get_status(self) -> Dict[str, Any]:
        try:
            r = requests.get(f"{self.tts_url}/health", timeout=2)
            if r.status_code == 200:
                data = r.json()
                return {
                    "online": True,
                    "model_loaded": data.get("model_loaded", False),
                    "voices": data.get("voices", []),
                    "message": "F5-TTS Voice Server активен",
                }
        except Exception as e:
            return {
                "online": False,
                "model_loaded": False,
                "voices": ["jarvis", "titan_quest"],
                "message": f"F5-TTS недоступен: {e}",
            }
        return {"online": False, "model_loaded": False, "message": "F5-TTS оффлайн"}

    def get_voices(self) -> List[Dict[str, str]]:
        return [
            {"id": "jarvis", "name": "Мужской голос", "description": "Мужской голос ассистента"},
            {"id": "titan_quest", "name": "Женский голос", "description": "Женский дикторский голос"},
        ]

    def synthesize_speech(self, text: str, voice: str = "jarvis", speed: float = 1.0, output_path: str = None) -> Dict[str, Any]:
        clean_text = text.strip()
        if not clean_text:
            raise ValueError("Текст для озвучки не может быть пустым")

        if not output_path:
            output_path = os.path.join(TEMP_DIR, f"speech_{os.urandom(4).hex()}.wav")
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        audio_bytes = None
        try:
            resp = requests.post(
                f"{self.tts_url}/v1/audio/speech",
                json={
                    "model": "f5-tts",
                    "input": clean_text,
                    "voice": voice,
                    "speed": speed,
                    "response_format": "wav",
                },
                timeout=3,
            )
            if resp.status_code == 200:
                audio_bytes = resp.content
        except Exception:
            pass

        if not audio_bytes:
            from shared.tts_job_manager import synthesize_builtin_edge_tts
            audio_bytes = synthesize_builtin_edge_tts(clean_text, voice=voice, speed=speed)

        with open(output_path, "wb") as f:
            f.write(audio_bytes)

        duration_sec = 0.0
        try:
            with wave.open(output_path, "rb") as wf:
                duration_sec = round(wf.getnframes() / float(wf.getframerate()), 2)
        except Exception:
            pass

        return {
            "audio_path": output_path,
            "duration_sec": duration_sec,
            "voice": voice,
            "text": clean_text,
        }
