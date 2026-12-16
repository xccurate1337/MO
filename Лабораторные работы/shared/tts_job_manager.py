import asyncio
import os
import re
import shutil
import struct
import subprocess
import tempfile
import threading
import time
import urllib.request
import uuid
import requests

_TTS_JOBS = {}
_TTS_LOCK = threading.Lock()
_SILERO_LOCK = threading.Lock()
_SILERO_MODEL = None

_UNITS = ("", "один", "два", "три", "четыре", "пять", "шесть", "семь", "восемь", "девять")
_UNITS_FEM = ("", "одна", "две", "три", "четыре", "пять", "шесть", "семь", "восемь", "девять")
_TEENS = ("десять", "одиннадцать", "двенадцать", "тринадцать", "четырнадцать", "пятнадцать", "шестнадцать", "семнадцать", "восемнадцать", "девятнадцать")
_TENS = ("", "десять", "двадцать", "тридцать", "сорок", "пятьдесят", "шестьдесят", "семьдесят", "восемьдесят", "девяносто")
_HUNDREDS = ("", "сто", "двести", "триста", "четыреста", "пятьсот", "шестьсот", "семьсот", "восемьсот", "девятьсот")

_TERM_MAP = [
    (r"\bF5-?TTS\b", "эф пять ти ти эс"),
    (r"\bLTX-Video\b", "эл ти икс видео"),
    (r"\bYOLO-World\b", "йоло ворлд"),
    (r"\bOpen\s+WebUI\b", "опен веб ю ай"),
    (r"\bChatGPT\b", "чат джи пи ти"),
    (r"\bDeepSeek\b", "дипсик"),
    (r"\bLatentSync\b", "латент синк"),
    (r"\bpgvector\b", "пи джи вектор"),
    (r"\bFastAPI\b", "фаст эй пи ай"),
    (r"\bPyTorch\b", "пайторч"),
    (r"\bOllama\b", "оллама"),
    (r"\bDocker\b", "докер"),
    (r"\bPython\b", "пайтон"),
    (r"\bNVIDIA\b", "энвидиа"),
    (r"\bCUDA\b", "куда"),
    (r"\bVRAM\b", "видеопамять"),
    (r"\bHTTPS\b", "эйч ти ти пи эс"),
    (r"\bHTTP\b", "эйч ти ти пи"),
    (r"\bJSON\b", "джейсон"),
    (r"\bQwen\b", "квен"),
    (r"\bLlama\b", "лама"),
    (r"\bYOLO\b", "йоло"),
    (r"\bRAG\b", "рэг"),
    (r"\bLLM\b", "эл эл эм"),
    (r"\bTTS\b", "ти ти эс"),
    (r"\bGPU\b", "джи пи ю"),
    (r"\bCPU\b", "си пи ю"),
    (r"\bAPI\b", "эй пи ай"),
    (r"\bSQL\b", "эс кью эл"),
    (r"\bGPT\b", "джи пи ти"),
    (r"\bUI\b", "ю ай"),
    (r"\bUX\b", "ю икс"),
    (r"\bML\b", "эм эл"),
    (r"\bAI\b", "эй ай"),
]

_DIGRAPH_MAP = [
    ("tion", "шн"), ("sion", "жн"), ("sch", "ш"), ("sh", "ш"), ("ch", "ч"),
    ("th", "т"), ("ph", "ф"), ("qu", "кв"), ("ck", "к"), ("oo", "у"),
    ("ee", "и"), ("ea", "и"), ("ai", "эй"), ("ay", "эй"), ("oi", "ой"),
    ("oy", "ой"), ("ou", "ау"), ("ow", "ау"), ("ya", "я"), ("yo", "йо"),
    ("yu", "ю"), ("ye", "е"), ("zh", "ж"), ("kh", "х"), ("ts", "ц"),
]

_CHAR_MAP = {
    "a": "а", "b": "б", "c": "к", "d": "д", "e": "е", "f": "ф", "g": "г",
    "h": "х", "i": "и", "j": "дж", "k": "к", "l": "л", "m": "м", "n": "н",
    "o": "о", "p": "п", "q": "к", "r": "р", "s": "с", "t": "т", "u": "у",
    "v": "в", "w": "в", "x": "кс", "y": "и", "z": "з",
}


def _prune_jobs():
    if len(_TTS_JOBS) <= 40:
        return
    oldest = sorted(_TTS_JOBS.items(), key=lambda kv: kv[1]["created_at"])[: len(_TTS_JOBS) - 40]
    for jid, _ in oldest:
        _TTS_JOBS.pop(jid, None)


def _clean_tts_text(text: str) -> str:
    cleaned = re.sub(r"```[\s\S]*?```", "", text or "")
    cleaned = re.sub(r"https?://\S+", " ссылка ", cleaned)
    cleaned = re.sub(r"`([^`]+)`", r"\1", cleaned)
    cleaned = re.sub(r"[*_#~>`\[\]()]+", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned or "Текст для озвучивания не указан."


def _triad_to_words(n: int, female: bool = False) -> str:
    parts = []
    h = n // 100
    t = (n // 10) % 10
    u = n % 10
    if h:
        parts.append(_HUNDREDS[h])
    if t == 1:
        parts.append(_TEENS[u])
    else:
        if t:
            parts.append(_TENS[t])
        if u:
            parts.append((_UNITS_FEM if female else _UNITS)[u])
    return " ".join(parts)


def _plural_form(n: int, forms: tuple) -> str:
    n_abs = abs(n) % 100
    if 11 <= n_abs <= 19:
        return forms[2]
    last = n_abs % 10
    if last == 1:
        return forms[0]
    if 2 <= last <= 4:
        return forms[1]
    return forms[2]


def _int_to_ru(n: int) -> str:
    if n == 0:
        return "ноль"
    if n < 0:
        return "минус " + _int_to_ru(-n)
    if n > 999999999:
        digits = ["ноль", "один", "два", "три", "четыре", "пять", "шесть", "семь", "восемь", "девять"]
        return " ".join(digits[int(c)] for c in str(n))
    words = []
    millions = n // 1000000
    thousands = (n // 1000) % 1000
    rest = n % 1000
    if millions:
        words.append(_triad_to_words(millions, False))
        words.append(_plural_form(millions, ("миллион", "миллиона", "миллионов")))
    if thousands:
        words.append(_triad_to_words(thousands, True))
        words.append(_plural_form(thousands, ("тысяча", "тысячи", "тысяч")))
    if rest:
        words.append(_triad_to_words(rest, False))
    return " ".join(w for w in words if w)


def _transliterate_latin(word: str) -> str:
    low = word.lower()
    if len(low) <= 3 and low.isalpha() and not any(v in low for v in "aeiouy"):
        letter_names = {
            "b": "би", "c": "си", "d": "ди", "f": "эф", "g": "джи", "h": "эйч",
            "j": "джей", "k": "кей", "l": "эл", "m": "эм", "n": "эн", "p": "пи",
            "q": "кью", "r": "ар", "s": "эс", "t": "ти", "v": "ви", "w": "дабл ю",
            "x": "икс", "z": "зет",
        }
        return " ".join(letter_names.get(ch, ch) for ch in low)
    out = []
    i = 0
    while i < len(low):
        matched = False
        for src, dst in _DIGRAPH_MAP:
            if low.startswith(src, i):
                out.append(dst)
                i += len(src)
                matched = True
                break
        if not matched:
            ch = low[i]
            if ch == "c" and i + 1 < len(low) and low[i + 1] in "eiy":
                out.append("с")
            else:
                out.append(_CHAR_MAP.get(ch, ""))
            i += 1
    return "".join(out)


def _prepare_silero_text(text: str) -> str:
    s = _clean_tts_text(text)
    s = re.sub(r"([A-Za-z])(\d)", r"\1 \2", s)
    s = re.sub(r"(\d)([A-Za-z])", r"\1 \2", s)
    s = s.replace("%", " процентов ").replace("°C", " градусов ").replace("°", " градусов ")
    s = s.replace("№", " номер ").replace("&", " и ").replace("+", " плюс ").replace("=", " равно ")
    s = re.sub(r"(?<!\S)\.(?=\d)", "0.", s)
    s = re.sub(r"(\d+)\.(\d+)\.(\d+(?:\.\d+)*)", lambda m: " ".join(_int_to_ru(int(p)) for p in m.group(0).split(".") if p.isdigit()), s)
    s = re.sub(r"(\d+)[.,](\d+)", lambda m: f"{_int_to_ru(int(m.group(1)))} целых {_int_to_ru(int(m.group(2)))}", s)
    s = re.sub(r"\d+", lambda m: _int_to_ru(int(m.group(0))), s)
    for pat, repl in _TERM_MAP:
        s = re.sub(pat, f" {repl} ", s, flags=re.IGNORECASE)
    s = re.sub(r"[A-Za-z]+", lambda m: _transliterate_latin(m.group(0)), s)
    s = re.sub(r"[^а-яА-ЯёЁ\s.,!?;:\-—]", " ", s)
    s = re.sub(r"([.,!?;:])\1+", r"\1", s)
    s = re.sub(r"\s+([.,!?;:])", r"\1", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _split_chunks(text: str, max_len: int = 420):
    sentences = re.split(r"(?<=[.!?;])\s+", text)
    chunks = []
    cur = ""
    for sent in sentences:
        sent = sent.strip()
        if not sent or not re.search(r"[а-яА-ЯёЁ]", sent):
            continue
        if len(sent) > max_len:
            words = sent.split()
            part = ""
            for w in words:
                cand = f"{part} {w}".strip() if part else w
                if len(cand) > max_len and part:
                    chunks.append(part)
                    part = w
                else:
                    part = cand
            if part:
                if cur and len(cur) + 1 + len(part) <= max_len:
                    cur = f"{cur} {part}"
                else:
                    if cur:
                        chunks.append(cur)
                    cur = part
            continue
        cand = f"{cur} {sent}".strip() if cur else sent
        if len(cand) > max_len and cur:
            chunks.append(cur)
            cur = sent
        else:
            cur = cand
    if cur:
        chunks.append(cur)
    if not chunks:
        return ["Текст для озвучивания не указан."]
    return [c if c[-1] in ".!?" else f"{c}." for c in chunks]


def _pcm_to_wav(pcm: bytes, sr: int = 48000) -> bytes:
    n = len(pcm)
    hdr = struct.pack("<4sI4s4sIHHIIHH4sI", b"RIFF", 36 + n, b"WAVE", b"fmt ", 16, 1, 1, sr, sr * 2, 2, 16, b"data", n)
    return hdr + pcm


def _get_silero_model():
    global _SILERO_MODEL
    if _SILERO_MODEL is not None:
        return _SILERO_MODEL
    with _SILERO_LOCK:
        if _SILERO_MODEL is not None:
            return _SILERO_MODEL
        import torch
        candidates = [
            "/app/weights/tts/v4_ru.pt",
            os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "weights", "tts", "v4_ru.pt"),
            os.path.join(tempfile.gettempdir(), "v4_ru.pt"),
        ]
        model_path = next((p for p in candidates if os.path.isfile(p) and os.path.getsize(p) > 10_000_000), None)
        if not model_path:
            model_path = candidates[-1]
            urllib.request.urlretrieve("https://models.silero.ai/models/tts/ru/v4_ru.pt", model_path)
        torch.set_num_threads(max(1, min(4, os.cpu_count() or 2)))
        model = torch.package.PackageImporter(model_path).load_pickle("tts_models", "model")
        model.to(torch.device("cpu"))
        _SILERO_MODEL = model
        return _SILERO_MODEL


def _warmup_silero():
    try:
        _get_silero_model()
    except Exception:
        pass


threading.Thread(target=_warmup_silero, daemon=True).start()


def _synthesize_silero(text: str, voice: str = "jarvis", speed: float = 1.0, progress_cb=None) -> bytes:
    import torch

    sr = 48000
    is_female = voice in ("titan_quest", "oracle", "tq")
    speaker = "xenia" if is_female else "eugene"
    norm_text = _prepare_silero_text(text)
    chunks = _split_chunks(norm_text, max_len=420)
    model = _get_silero_model()

    pcm_parts = []
    fade_len = int(sr * 0.008)
    pause_pcm = bytes(int(sr * 0.14) * 2)

    total = len(chunks)
    for idx, chunk in enumerate(chunks):
        if progress_cb:
            progress_cb(min(92, 12 + int(((idx + 0.2) / total) * 78)), f"Синтез речи ({idx + 1}/{total})...")
        audio = model.apply_tts(text=chunk, speaker=speaker, sample_rate=sr, put_accent=True, put_yo=True)
        audio = audio.detach().cpu().float().flatten()
        if audio.numel() > fade_len * 2:
            ramp_in = torch.linspace(0.0, 1.0, fade_len)
            ramp_out = torch.linspace(1.0, 0.0, fade_len)
            audio[:fade_len] *= ramp_in
            audio[-fade_len:] *= ramp_out
        peak = float(audio.abs().max().item()) if audio.numel() else 0.0
        if peak > 0.92:
            audio = audio * (0.92 / peak)
        audio = torch.clamp(audio, -0.98, 0.98)
        pcm_int16 = (audio * 32767.0).round().to(torch.int16)
        pcm_parts.append(pcm_int16.numpy().tobytes())
        if idx < total - 1:
            pcm_parts.append(pause_pcm)
        if progress_cb:
            progress_cb(min(95, 15 + int(((idx + 1) / total) * 80)), f"Синтез речи ({idx + 1}/{total})...")

    wav_bytes = _pcm_to_wav(b"".join(pcm_parts), sr)
    sp = max(0.75, min(1.5, float(speed or 1.0)))
    if abs(sp - 1.0) > 0.03:
        try:
            import imageio_ffmpeg
            ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
            proc = subprocess.run(
                [ffmpeg_exe, "-y", "-i", "pipe:0", "-af", f"atempo={sp:.2f}", "-ar", str(sr), "-ac", "1", "-f", "wav", "pipe:1"],
                input=wav_bytes,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                check=True,
            )
            if proc.stdout:
                return proc.stdout
        except Exception:
            pass
    return wav_bytes


def _synthesize_espeak_offline(clean_text: str, is_female: bool) -> bytes:
    espeak_bin = shutil.which("espeak-ng") or shutil.which("espeak")
    if not espeak_bin:
        raise RuntimeError("espeak-ng not found")
    voice_arg = "ru+f3" if is_female else "ru+m3"
    fd, tmp_wav = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    try:
        subprocess.run(
            [espeak_bin, "-v", voice_arg, "-s", "150", "-w", tmp_wav, clean_text],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True,
        )
        with open(tmp_wav, "rb") as fp:
            return fp.read()
    finally:
        if os.path.exists(tmp_wav):
            os.remove(tmp_wav)


def synthesize_builtin_edge_tts(text: str, voice: str = "jarvis", speed: float = 1.0) -> bytes:
    try:
        return _synthesize_silero(text, voice=voice, speed=speed)
    except Exception:
        is_female = voice in ("titan_quest", "oracle", "tq")
        return _synthesize_espeak_offline(_clean_tts_text(text), is_female)


def _is_remote_tts_ready(tts_url: str) -> bool:
    try:
        r = requests.get(f"{tts_url}/health", timeout=0.6)
        if r.status_code == 200:
            data = r.json()
            return bool(data.get("model_loaded", True))
    except Exception:
        pass
    return False


def start_tts_job(tts_url: str, text: str, voice: str, speed: float = 1.0) -> str:
    job_id = uuid.uuid4().hex[:12]
    with _TTS_LOCK:
        _TTS_JOBS[job_id] = {
            "status": "running",
            "progress": 5,
            "stage": "Инициализация синтеза...",
            "audio": None,
            "error": None,
            "created_at": time.time(),
        }
        _prune_jobs()

    def _set_progress(pct: int, stage: str):
        with _TTS_LOCK:
            if job_id in _TTS_JOBS:
                _TTS_JOBS[job_id]["progress"] = max(_TTS_JOBS[job_id]["progress"], min(98, int(pct)))
                _TTS_JOBS[job_id]["stage"] = stage

    def _run():
        payload = {
            "model": "f5-tts",
            "input": text,
            "voice": voice,
            "response_format": "wav",
            "speed": speed,
        }
        remote_ready = _is_remote_tts_ready(tts_url)
        if remote_ready:
            try:
                r = requests.post(f"{tts_url}/v1/audio/speech_job", json=payload, timeout=2.0)
                if r.status_code == 200:
                    remote_id = r.json().get("job_id")
                    if remote_id:
                        deadline = time.time() + 45
                        while time.time() < deadline:
                            st = requests.get(f"{tts_url}/v1/audio/speech_job/{remote_id}", timeout=3)
                            if st.status_code != 200:
                                break
                            info = st.json()
                            _set_progress(int(info.get("progress", 0)), info.get("stage", "Синтез речи..."))
                            if info.get("status") == "completed":
                                aud = requests.get(f"{tts_url}/v1/audio/speech_job/{remote_id}/audio", timeout=20)
                                if aud.status_code == 200:
                                    with _TTS_LOCK:
                                        _TTS_JOBS[job_id]["status"] = "completed"
                                        _TTS_JOBS[job_id]["progress"] = 100
                                        _TTS_JOBS[job_id]["stage"] = "Готово"
                                        _TTS_JOBS[job_id]["audio"] = aud.content
                                    return
                                break
                            if info.get("status") == "failed":
                                break
                            time.sleep(0.2)
            except Exception:
                pass

        try:
            _set_progress(12, "Подготовка текста...")
            wav_audio = _synthesize_silero(text, voice=voice, speed=speed, progress_cb=_set_progress)
            with _TTS_LOCK:
                _TTS_JOBS[job_id]["status"] = "completed"
                _TTS_JOBS[job_id]["progress"] = 100
                _TTS_JOBS[job_id]["stage"] = "Готово"
                _TTS_JOBS[job_id]["audio"] = wav_audio
        except Exception as exc:
            try:
                is_female = voice in ("titan_quest", "oracle", "tq")
                wav_audio = _synthesize_espeak_offline(_clean_tts_text(text), is_female)
                with _TTS_LOCK:
                    _TTS_JOBS[job_id]["status"] = "completed"
                    _TTS_JOBS[job_id]["progress"] = 100
                    _TTS_JOBS[job_id]["stage"] = "Готово"
                    _TTS_JOBS[job_id]["audio"] = wav_audio
            except Exception:
                with _TTS_LOCK:
                    _TTS_JOBS[job_id]["status"] = "failed"
                    _TTS_JOBS[job_id]["error"] = str(exc)

    threading.Thread(target=_run, daemon=True).start()
    return job_id


def get_tts_job(job_id: str):
    with _TTS_LOCK:
        job = _TTS_JOBS.get(job_id)
        if not job:
            return None
        return {
            "job_id": job_id,
            "status": job["status"],
            "progress": job["progress"],
            "stage": job["stage"],
            "audio_ready": bool(job["audio"]),
            "error": job["error"],
        }


def get_tts_job_audio(job_id: str):
    with _TTS_LOCK:
        job = _TTS_JOBS.get(job_id)
        if not job:
            return None
        return job.get("audio")
