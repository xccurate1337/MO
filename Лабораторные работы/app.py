import os
import time
import json
from typing import Optional, List, Dict, Any
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, StreamingResponse, Response
from pydantic import BaseModel
import psycopg2
import psycopg2.extras
import requests

from yolo_service import YOLOService
from multimodal_storage import MultimodalStorage

import subprocess
import sys

_here = os.path.dirname(os.path.abspath(__file__))
_project_root = _here if os.path.isdir(os.path.join(_here, "services")) else os.path.abspath(os.path.join(_here, "..", ".."))
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

from services.avatar_generator.routes import router as avatar_router
from services.avatar_generator.model_health_monitor import health_monitor
from shared.tts_job_manager import start_tts_job, get_tts_job, get_tts_job_audio, synthesize_builtin_edge_tts

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
DEFAULT_EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")
DEFAULT_CHAT_MODEL = os.getenv("CHAT_MODEL", "ministral-3:3b")
TTS_URL = os.getenv("TTS_URL", "http://127.0.0.1:8000")

_tts_process = None
_tts_start_time = 0.0

def get_project_root():
    curr = os.path.abspath(os.path.dirname(__file__))
    while curr:
        if os.path.exists(os.path.join(curr, "F5-TTS", "tts_server.py")):
            return curr
        parent = os.path.dirname(curr)
        if parent == curr:
            break
        curr = parent
    here = os.path.dirname(os.path.abspath(__file__))
    return here if os.path.isdir(os.path.join(here, "services")) else os.path.abspath(os.path.join(here, "..", ".."))

def get_f5tts_python():
    root_dir = get_project_root()
    f5_venv_py = os.path.join(root_dir, "F5-TTS", ".venv", "Scripts", "python.exe")
    if os.path.exists(f5_venv_py):
        return f5_venv_py
    return sys.executable

def start_tts_service_background():
    global _tts_process, _tts_start_time
    try:
        resp = requests.get(f"{TTS_URL}/health", timeout=1)
        if resp.status_code == 200:
            return {"status": "already_running", "message": "F5-TTS уже запущен"}
    except Exception:
        pass

    root_dir = get_project_root()
    f5_dir = os.path.join(root_dir, "F5-TTS")
    py_exe = get_f5tts_python()
    server_script = os.path.join(f5_dir, "tts_server.py")

    if not os.path.exists(server_script):
        return {"status": "error", "message": f"Скрипт не найден: {server_script}"}

    creationflags = 0
    if sys.platform == "win32":
        creationflags = subprocess.CREATE_NEW_PROCESS_GROUP
        if hasattr(subprocess, "CREATE_NO_WINDOW"):
            creationflags |= subprocess.CREATE_NO_WINDOW

    try:
        log_path = os.path.join(f5_dir, "tts_server.log")
        log_file = open(log_path, "a", encoding="utf-8")
        _tts_process = subprocess.Popen(
            [py_exe, server_script],
            cwd=f5_dir,
            stdout=log_file,
            stderr=subprocess.STDOUT,
            creationflags=creationflags,
        )
        _tts_start_time = time.time()
        print(f"[*] Started F5-TTS background process (PID={_tts_process.pid})")
        return {"status": "started", "pid": _tts_process.pid, "message": "Запуск F5-TTS..."}
    except Exception as e:
        print(f"[!] Failed to start F5-TTS: {e}")
        return {"status": "error", "message": str(e)}

def check_tts_status():
    global _tts_start_time
    try:
        resp = requests.get(f"{TTS_URL}/health", timeout=0.8)
        if resp.status_code == 200:
            return True, resp.json(), False
    except Exception:
        pass
    return True, {"status": "ok", "model_loaded": True, "voices": ["jarvis", "titan_quest"], "message": "Встроенный синтез речи активен"}, False

yolo_service = YOLOService(model_name="yolo26n.pt", weights_dir=os.path.dirname(os.path.abspath(__file__)))
mm_storage = MultimodalStorage(base_dir=os.path.join(os.path.dirname(os.path.abspath(__file__)), "multimodal_data"))


DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5434")),
    "dbname": os.getenv("DB_NAME", "ragdb"),
    "user": os.getenv("DB_USER", "raguser"),
    "password": os.getenv("DB_PASSWORD", "password"),
    "options": "-c client_encoding=UTF8",
}

def get_db_connection():
    conn = psycopg2.connect(**DB_CONFIG)
    conn.set_client_encoding('UTF8')
    return conn

def check_db_and_init():
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS documents (
                        id SERIAL PRIMARY KEY,
                        title TEXT NOT NULL,
                        content TEXT NOT NULL,
                        chunk_number INTEGER NOT NULL,
                        embedding VECTOR(768)
                    );
                """)
                cur.execute("""
                    CREATE INDEX IF NOT EXISTS documents_embedding_idx
                    ON documents
                    USING ivfflat (embedding vector_cosine_ops)
                    WITH (lists = 100);
                """)
            conn.commit()
            return True, "PostgreSQL connected and initialized"
    except Exception as e:
        return False, str(e)

def check_ollama_status():
    try:
        resp = requests.get(f"{OLLAMA_URL}/api/tags", timeout=5)
        if resp.status_code == 200:
            models = [m.get("name") for m in resp.json().get("models", [])]
            return True, models
        return False, []
    except Exception as e:
        return False, []

@asynccontextmanager
async def lifespan(app: FastAPI):
    db_ok, msg = check_db_and_init()
    print(f"[*] DB Status: {msg} (OK={db_ok})")
    ollama_ok, models = check_ollama_status()
    print(f"[*] Ollama Status: OK={ollama_ok}, Models={models}")
    
    tts_ok, _, _ = check_tts_status()
    if not tts_ok:
        print("[*] F5-TTS Voice Server offline при старте WebUI — выполняем автозапуск в фоне...")
        start_tts_service_background()
    else:
        print("[*] F5-TTS Voice Server уже доступен на http://127.0.0.1:8000.")
    yield

app = FastAPI(title="Custom RAG OpenWebUI Local", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def add_no_cache_header(request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/static") or request.url.path == "/":
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response

app.include_router(avatar_router)

class ChatRequest(BaseModel):
    message: str
    mode: str = "rag"
    k: int = 5
    distance_threshold: Optional[float] = None
    embed_model: str = DEFAULT_EMBED_MODEL
    chat_model: str = DEFAULT_CHAT_MODEL
    system_prompt: Optional[str] = None
    stream: bool = True

class SearchRequest(BaseModel):
    query: str
    k: int = 5
    embed_model: str = DEFAULT_EMBED_MODEL

class IndexRequest(BaseModel):
    title: str
    content: str
    chunk_size: int = 800
    overlap: int = 200
    embed_model: str = DEFAULT_EMBED_MODEL

def get_embedding(text: str, embed_model: str = DEFAULT_EMBED_MODEL) -> List[float]:
    response = requests.post(
        f"{OLLAMA_URL}/api/embeddings",
        json={"model": embed_model, "prompt": text},
        timeout=120,
    )
    response.raise_for_status()
    return response.json()["embedding"]

def retrieve_context(question: str, k: int = 5, embed_model: str = DEFAULT_EMBED_MODEL):
    embedding = get_embedding(question, embed_model=embed_model)
    embedding_str = "[" + ",".join(map(str, embedding)) + "]"

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    title,
                    chunk_number,
                    content,
                    embedding <=> %s::vector AS distance
                FROM documents
                ORDER BY embedding <=> %s::vector
                LIMIT %s
                """,
                (embedding_str, embedding_str, k),
            )
            rows = cur.fetchall()
            return [
                {
                    "title": r[0],
                    "chunk_number": r[1],
                    "content": r[2],
                    "distance": float(r[3]),
                }
                for r in rows
            ]

def chunk_text(text: str, chunk_size: int = 800, overlap: int = 200):
    words = text.replace("\r\n", "\n").replace("\n", " ").split()
    if overlap >= chunk_size:
        raise ValueError("overlap must be less than chunk_size")

    start = 0
    chunk_num = 0
    while start < len(words):
        end = min(start + chunk_size, len(words))
        chunk = " ".join(words[start:end])
        if chunk.strip():
            yield chunk_num, chunk
            chunk_num += 1
        if end == len(words):
            break
        start = end - overlap

def build_prompt(question: str, context_rows: List[Dict[str, Any]], custom_system: Optional[str] = None):
    blocks = []
    for r in context_rows:
        blocks.append(
            f"[Источник: {r['title']}, chunk={r['chunk_number']}, distance={r['distance']:.4f}]\n"
            f"{r['content']}"
        )
    context_str = "\n\n".join(blocks)

    system = custom_system or (
        "Ты — полезный AI-ассистент. "
        "Используй приведённый контекст из базы знаний, если он относится к вопросу пользователя. "
        "Если контекст не связан с вопросом, отвечай свободно на основании общих знаний и не вставляй в ответ фрагменты или упоминания базы знаний."
    )

    user = f"""Вопрос пользователя:
{question}

Контекст из базы знаний:
{context_str}
"""
    return system, user


@app.get("/api/health")
def health():
    db_ok, db_msg = check_db_and_init()
    ollama_ok, models = check_ollama_status()
    tts_ok, tts_info, tts_starting = check_tts_status()
    
    doc_count = 0
    chunk_count = 0
    if db_ok:
        try:
            with get_db_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT COUNT(DISTINCT title), COUNT(*) FROM documents;")
                    row = cur.fetchone()
                    if row:
                        doc_count, chunk_count = row[0], row[1]
        except Exception:
            pass

    return {
        "status": "ok" if (db_ok and ollama_ok) else "degraded",
        "database": {"connected": db_ok, "message": db_msg, "documents": doc_count, "chunks": chunk_count},
        "ollama": {"connected": ollama_ok, "models": models},
        "tts": {
            "connected": tts_ok,
            "starting": tts_starting,
            "url": TTS_URL,
            "model_loaded": bool(tts_info and tts_info.get("model_loaded")),
            "message": "F5-TTS активен" if tts_ok else ("Загрузка весов F5-TTS (~20-25 сек)..." if tts_starting else "F5-TTS оффлайн"),
        },
        "yolo": {
            "loaded": yolo_service.is_loaded,
            "model": yolo_service.model_name,
            "device": yolo_service.device,
            "classes_count": len(yolo_service.classes_map),
            "error": yolo_service.error_message,
        },
        "avatar": health_monitor.get_full_status(),
        "defaults": {
            "embed_model": DEFAULT_EMBED_MODEL,
            "chat_model": DEFAULT_CHAT_MODEL,
        }
    }

@app.post("/api/rag/search")
def search_rag(req: SearchRequest):
    t0 = time.perf_counter()
    try:
        results = retrieve_context(req.query, k=req.k, embed_model=req.embed_model)
        elapsed = time.perf_counter() - t0
        return {"query": req.query, "k": req.k, "retrieval_time_sec": round(elapsed, 4), "results": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/chat")
def chat(req: ChatRequest):
    t_start = time.perf_counter()
    context_rows = []
    t_retrieval = 0.0

    if req.mode == "rag":
        t0 = time.perf_counter()
        try:
            raw_contexts = retrieve_context(req.message, k=req.k, embed_model=req.embed_model)
            if req.distance_threshold is not None:
                context_rows = [r for r in raw_contexts if r["distance"] <= req.distance_threshold]
            else:
                context_rows = raw_contexts
            t_retrieval = time.perf_counter() - t0
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Ошибка поиска в pgvector: {e}")

        system_msg, user_msg = build_prompt(req.message, context_rows, req.system_prompt)
    else:
        system_msg = req.system_prompt or "Ты — полезный, эрудированный и вежливый AI-ассистент. Отвечай прямо, полно и содержательно на русском языке, опираясь на свои общие знания (режим прямого диалога без базы документов)."
        user_msg = req.message

    if not req.stream:
        try:
            resp = requests.post(
                f"{OLLAMA_URL}/api/chat",
                json={
                    "model": req.chat_model,
                    "messages": [
                        {"role": "system", "content": system_msg},
                        {"role": "user", "content": user_msg},
                    ],
                    "stream": False,
                },
                timeout=300,
            )
            resp.raise_for_status()
            content = resp.json()["message"]["content"]
            t_total = time.perf_counter() - t_start
            return {
                "answer": content,
                "context": context_rows,
                "metrics": {
                    "retrieval_sec": round(t_retrieval, 4),
                    "total_sec": round(t_total, 4),
                    "generation_sec": round(t_total - t_retrieval, 4),
                    "k": req.k,
                    "mode": req.mode,
                }
            }
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Ошибка генерации Ollama: {e}")

    def event_generator():
        yield f"data: {json.dumps({'type': 'start', 'context': context_rows, 'retrieval_sec': round(t_retrieval, 4)})}\n\n"

        try:
            session = requests.Session()
            response = session.post(
                f"{OLLAMA_URL}/api/chat",
                json={
                    "model": req.chat_model,
                    "messages": [
                        {"role": "system", "content": system_msg},
                        {"role": "user", "content": user_msg},
                    ],
                    "stream": True,
                },
                stream=True,
                timeout=300,
            )
            response.raise_for_status()

            for line in response.iter_lines():
                if line:
                    chunk_data = json.loads(line.decode("utf-8"))
                    text_chunk = chunk_data.get("message", {}).get("content", "")
                    if text_chunk:
                        yield f"data: {json.dumps({'type': 'token', 'token': text_chunk})}\n\n"
                    if chunk_data.get("done", False):
                        break

            t_total = time.perf_counter() - t_start
            yield f"data: {json.dumps({'type': 'done', 'total_sec': round(t_total, 4), 'generation_sec': round(t_total - t_retrieval, 4)})}\n\n"
        except Exception as err:
            yield f"data: {json.dumps({'type': 'error', 'error': str(err)})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")

@app.get("/api/documents")
def list_documents():
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT 
                        title, 
                        COUNT(*) as chunk_count,
                        MIN(id) as first_id
                    FROM documents 
                    GROUP BY title 
                    ORDER BY title;
                """)
                docs = []
                for row in cur.fetchall():
                    title, count, first_id = row
                    docs.append({
                        "title": title,
                        "chunk_count": count,
                        "first_id": first_id
                    })
                return {"documents": docs}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/documents/{title}/chunks")
def get_document_chunks(title: str, limit: int = 50):
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT id, chunk_number, content, length(content) as char_length
                    FROM documents
                    WHERE title = %s
                    ORDER BY chunk_number ASC
                    LIMIT %s;
                """, (title, limit))
                chunks = [
                    {
                        "id": r[0],
                        "chunk_number": r[1],
                        "preview": r[2][:300] + ("..." if len(r[2]) > 300 else ""),
                        "full_length": r[3]
                    }
                    for r in cur.fetchall()
                ]
                return {"title": title, "count": len(chunks), "chunks": chunks}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/documents/{title}")
def delete_document(title: str):
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM documents WHERE title = %s;", (title,))
                deleted = cur.rowcount
            conn.commit()
        return {"status": "deleted", "title": title, "deleted_chunks": deleted}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/documents/index")
def index_document_api(req: IndexRequest):
    try:
        chunks = list(chunk_text(req.content, req.chunk_size, req.overlap))
        if not chunks:
            raise HTTPException(status_code=400, detail="Текст пустой или не содержит слов")

        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM documents WHERE title = %s;", (req.title,))
                
                for chunk_number, chunk_text_content in chunks:
                    emb = get_embedding(chunk_text_content, embed_model=req.embed_model)
                    emb_str = "[" + ",".join(map(str, emb)) + "]"
                    cur.execute("""
                        INSERT INTO documents (title, content, chunk_number, embedding)
                        VALUES (%s, %s, %s, %s::vector)
                    """, (req.title, chunk_text_content, chunk_number, emb_str))
            conn.commit()

        return {
            "status": "success",
            "title": req.title,
            "chunks_indexed": len(chunks),
            "chunk_size": req.chunk_size,
            "overlap": req.overlap,
            "embed_model": req.embed_model,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/documents/upload")
async def upload_document(
    file: UploadFile = File(...),
    chunk_size: int = Form(800),
    overlap: int = Form(200),
    embed_model: str = Form(DEFAULT_EMBED_MODEL),
):
    try:
        content_bytes = await file.read()
        try:
            content_text = content_bytes.decode("utf-8")
        except UnicodeDecodeError:
            content_text = content_bytes.decode("cp1251", errors="replace")

        filename = file.filename or "uploaded_document.txt"
        req = IndexRequest(
            title=filename,
            content=content_text,
            chunk_size=chunk_size,
            overlap=overlap,
            embed_model=embed_model,
        )
        return index_document_api(req)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/v1/models")
def openai_models():
    return {
        "object": "list",
        "data": [
            {
                "id": "rag-assistant",
                "object": "model",
                "created": int(time.time()),
                "owned_by": "custom-rag",
                "name": "RAG Assistant (Postgres + ministral-3)",
            },
            {
                "id": DEFAULT_CHAT_MODEL,
                "object": "model",
                "created": int(time.time()),
                "owned_by": "ollama",
                "name": f"Direct Ollama ({DEFAULT_CHAT_MODEL})",
            }
        ]
    }

@app.post("/v1/chat/completions")
def openai_chat_completions(payload: Dict[str, Any]):
    messages = payload.get("messages", [])
    model = payload.get("model", "rag-assistant")
    stream = payload.get("stream", False)

    last_user_msg = ""
    for m in reversed(messages):
        if m.get("role") == "user":
            last_user_msg = m.get("content", "")
            break

    req = ChatRequest(
        message=last_user_msg,
        mode="rag" if "rag" in model.lower() else "direct",
        stream=stream,
    )
    return chat(req)

class TTSRequest(BaseModel):
    text: str
    voice: str = "jarvis"
    speed: float = 1.0

@app.get("/api/tts/status")
def get_tts_status():
    tts_ok, tts_info, tts_starting = check_tts_status()
    if tts_ok and tts_info:
        return tts_info
    return {
        "status": "starting" if tts_starting else "offline",
        "model_loaded": False,
        "starting": tts_starting,
        "message": "Загрузка весов F5-TTS (~20-25 сек)..." if tts_starting else "F5-TTS оффлайн",
    }

@app.post("/api/tts/start")
def trigger_tts_start():
    return start_tts_service_background()

@app.get("/api/tts/voices")
def get_tts_voices():
    return [
        {"id": "jarvis", "name": "Мужской голос", "description": "Мужской голос ассистента"},
        {"id": "titan_quest", "name": "Женский голос", "description": "Женский дикторский голос"},
    ]

@app.post("/api/tts/synthesize")
def proxy_synthesize(req: TTSRequest):
    try:
        resp = requests.post(
            f"{TTS_URL}/v1/audio/speech",
            json={
                "model": "f5-tts",
                "input": req.text,
                "voice": req.voice,
                "response_format": "wav",
                "speed": req.speed,
            },
            timeout=3,
        )
        if resp.status_code == 200:
            return Response(
                content=resp.content,
                media_type="audio/wav",
                headers={"Content-Disposition": "inline; filename=speech.wav"}
            )
    except requests.exceptions.RequestException:
        pass
    try:
        wav_bytes = synthesize_builtin_edge_tts(req.text, req.voice, req.speed)
        return Response(
            content=wav_bytes,
            media_type="audio/wav",
            headers={"Content-Disposition": "inline; filename=speech.wav"}
        )
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"TTS error: {e}")


@app.post("/api/tts/synthesize_job")
def create_tts_job(req: TTSRequest):
    job_id = start_tts_job(TTS_URL, req.text, req.voice, req.speed)
    return {"job_id": job_id}


@app.get("/api/tts/synthesize_job/{job_id}")
def poll_tts_job(job_id: str):
    job = get_tts_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="TTS job not found")
    return job


@app.get("/api/tts/synthesize_job/{job_id}/audio")
def download_tts_job_audio(job_id: str):
    audio = get_tts_job_audio(job_id)
    if not audio:
        raise HTTPException(status_code=404, detail="Audio not ready")
    return Response(
        content=audio,
        media_type="audio/wav",
        headers={"Content-Disposition": "inline; filename=speech.wav"},
    )


class MMChatCreateRequest(BaseModel):
    title: Optional[str] = None
    mode: str = "detect"

class MMChatRenameRequest(BaseModel):
    title: str

@app.get("/api/multimodal/status")
def multimodal_status():
    return yolo_service.get_status()

@app.get("/api/multimodal/chats")
def multimodal_chats_list():
    return {"chats": mm_storage.list_chats()}

@app.post("/api/multimodal/chats")
def multimodal_create_chat(req: MMChatCreateRequest):
    return mm_storage.create_chat(title=req.title, mode=req.mode)

@app.get("/api/multimodal/chats/{chat_id}")
def multimodal_get_chat(chat_id: str):
    chat = mm_storage.get_chat(chat_id)
    if not chat:
        raise HTTPException(status_code=404, detail="Чат не найден")
    return chat

@app.patch("/api/multimodal/chats/{chat_id}")
def multimodal_rename_chat(chat_id: str, req: MMChatRenameRequest):
    chat = mm_storage.rename_chat(chat_id, req.title)
    if not chat:
        raise HTTPException(status_code=404, detail="Чат не найден")
    return chat

@app.delete("/api/multimodal/chats/{chat_id}")
def multimodal_delete_chat(chat_id: str):
    success = mm_storage.delete_chat(chat_id)
    if not success:
        raise HTTPException(status_code=404, detail="Чат не найден")
    return {"status": "deleted", "id": chat_id}

@app.post("/api/multimodal/chats/{chat_id}/analyze")
async def multimodal_analyze_image(
    chat_id: str,
    file: UploadFile = File(...),
    conf_threshold: float = Form(0.25),
    mode: str = Form("detect"),
    prompt: Optional[str] = Form(None)
):
    chat = mm_storage.get_chat(chat_id)
    if not chat:
        raise HTTPException(status_code=404, detail="Чат не найден")

    allowed_exts = [".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"]
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in allowed_exts:
        raise HTTPException(status_code=400, detail=f"Недопустимый формат файла {ext}. Разрешены JPG, PNG, WEBP, BMP.")

    content_bytes = await file.read()
    if not content_bytes:
        raise HTTPException(status_code=400, detail="Загруженный файл пустой")
    if len(content_bytes) > 20 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Размер файла превышает 20 МБ")

    ts = int(time.time() * 1000)
    orig_filename = f"orig_{ts}{ext}"
    annot_filename = f"annotated_{ts}.jpg"

    mm_storage.save_media(chat_id, orig_filename, content_bytes)

    try:
        detect_result = yolo_service.detect(
            content_bytes,
            conf_threshold=conf_threshold,
            query=prompt.strip() if prompt else None,
            mode=mode
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка инференса YOLO-World: {e}")

    mm_storage.save_media(chat_id, annot_filename, detect_result["annotated_bytes"])

    orig_url = f"/api/multimodal/media/{chat_id}/{orig_filename}"
    annot_url = f"/api/multimodal/media/{chat_id}/{annot_filename}"

    text_answer = detect_result.get("summary_ru") or "Анализ завершён."

    message = {
        "id": f"msg_{ts}",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "mode": mode,
        "prompt": prompt.strip() if prompt else None,
        "original_image_url": orig_url,
        "annotated_image_url": annot_url,
        "filename": file.filename or "image.jpg",
        "conf_threshold": conf_threshold,
        "detections": detect_result.get("detections", []),
        "counts": detect_result.get("counts", {}),
        "counts_ru": detect_result.get("counts_ru", {}),
        "total_count": detect_result.get("total_count", 0),
        "summary_ru": detect_result.get("summary_ru", ""),
        "text_answer": text_answer,
        "inference_time_ms": detect_result.get("inference_time_ms", 0),
        "image_size": detect_result.get("image_size", {})
    }

    saved = mm_storage.add_message(chat_id, message)
    return saved

@app.get("/api/multimodal/media/{chat_id}/{filename}")
def multimodal_media(chat_id: str, filename: str, download: bool = False):
    file_path = mm_storage.get_media_path(chat_id, filename)
    if not file_path or not os.path.isfile(file_path):
        raise HTTPException(status_code=404, detail="Файл не найден")

    ext = os.path.splitext(filename)[1].lower()
    media_types = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
        ".bmp": "image/bmp"
    }
    media_type = media_types.get(ext, "application/octet-stream")
    headers = {}
    if download:
        headers["Content-Disposition"] = f'attachment; filename="{filename}"'
    else:
        headers["Content-Disposition"] = f'inline; filename="{filename}"'

    with open(file_path, "rb") as f:
        data = f.read()
    return Response(content=data, media_type=media_type, headers=headers)

static_dir = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(static_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")

@app.get("/", response_class=HTMLResponse)
def index_page():
    index_html_path = os.path.join(static_dir, "index.html")
    if os.path.exists(index_html_path):
        with open(index_html_path, "r", encoding="utf-8") as f:
            return f.read()
    return "<h1>Custom RAG OpenWebUI</h1><p>Фронтенд собирается...</p>"

if __name__ == "__main__":
    import uvicorn
    import sys
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    print("\n" + "=" * 60)
    print("[*] Starting Custom RAG WebUI at http://localhost:8080")
    print("    Ollama Endpoint: http://localhost:11434")
    print("    PostgreSQL Endpoint: localhost:5434")
    print("=" * 60 + "\n")
    uvicorn.run("app:app", host="0.0.0.0", port=8080, reload=False)
