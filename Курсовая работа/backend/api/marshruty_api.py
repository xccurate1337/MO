import os
import json
import uuid
import io
from datetime import datetime
from typing import Dict, Any, Optional
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import Response
import pandas as pd

from ..database.baza_dannyh import podklyuchenie_k_bd, DB_PATH
from ..ml.models.otsenka_riska import otsenshik, FEATURE_LABELS_RU
from ..rag.poisk_po_dokumentam import poiskovik, DOCS_DIR
from ..ollama.ii_klient import servis_ii

marshrutizator = APIRouter(prefix="/api")

BATCH_CACHE: Dict[str, pd.DataFrame] = {}


# Дашборд
@marshrutizator.get("/dashboard/stats")
# Сбор статистики для главной страницы (дашборда)
def statistika_glavnoi():
    conn = podklyuchenie_k_bd()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM evaluations ORDER BY created_at DESC")
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()

    total = len(rows)
    if total == 0:
        return {
            "total_count": 0,
            "low_risk_count": 0,
            "moderate_risk_count": 0,
            "high_risk_count": 0,
            "avg_probability": 0.0,
            "risk_distribution": [],
            "probability_histogram": [],
            "dynamics": [],
            "recent_evaluations": []
        }

    probs = [r["default_probability"] for r in rows]
    low_count = sum(1 for r in rows if r["risk_category"] == "Низкий")
    mod_count = sum(1 for r in rows if r["risk_category"] == "Средний")
    high_count = sum(1 for r in rows if r["risk_category"] == "Высокий")
    avg_prob = sum(probs) / total

    risk_distribution = [
        {"name": "Низкий риск", "value": low_count, "color": "#10B981"},
        {"name": "Средний риск", "value": mod_count, "color": "#F59E0B"},
        {"name": "Высокий риск", "value": high_count, "color": "#EF4444"}
    ]

    bins = [
        {"range": "0-10%", "count": 0},
        {"range": "10-20%", "count": 0},
        {"range": "20-30%", "count": 0},
        {"range": "30-40%", "count": 0},
        {"range": "40-50%", "count": 0},
        {"range": "50-60%", "count": 0},
        {"range": "60%+", "count": 0}
    ]
    for p in probs:
        pct = p * 100
        if pct < 10:
            bins[0]["count"] += 1
        elif pct < 20:
            bins[1]["count"] += 1
        elif pct < 30:
            bins[2]["count"] += 1
        elif pct < 40:
            bins[3]["count"] += 1
        elif pct < 50:
            bins[4]["count"] += 1
        elif pct < 60:
            bins[5]["count"] += 1
        else:
            bins[6]["count"] += 1

    df_evals = pd.DataFrame(rows)
    df_evals["date"] = pd.to_datetime(df_evals["created_at"]).dt.strftime("%d.%m")
    dyn_group = df_evals.groupby("date").agg(
        total=("id", "count"),
        avg_prob=("default_probability", "mean"),
        high_risk=("risk_category", lambda x: (x == "Высокий").sum())
    ).reset_index().tail(7)

    dynamics = [
        {
            "date": r["date"],
            "total": int(r["total"]),
            "avg_risk": round(float(r["avg_prob"]) * 100, 1),
            "high_risk": int(r["high_risk"])
        }
        for _, r in dyn_group.iterrows()
    ]

    recent = [
        {
            "id": r["id"],
            "application_id": r["application_id"],
            "created_at": r["created_at"],
            "borrower_name": r["borrower_name"],
            "limit_bal": r["limit_bal"],
            "default_probability": round(r["default_probability"], 4),
            "default_percentage": round(r["default_probability"] * 100, 1),
            "risk_category": r["risk_category"],
            "model_used": r["model_used"]
        }
        for r in rows[:8]
    ]

    return {
        "total_count": total,
        "low_risk_count": low_count,
        "moderate_risk_count": mod_count,
        "high_risk_count": high_count,
        "low_risk_percent": round(low_count / total * 100, 1),
        "moderate_risk_percent": round(mod_count / total * 100, 1),
        "high_risk_percent": round(high_count / total * 100, 1),
        "avg_probability": round(avg_prob, 4),
        "avg_percentage": round(avg_prob * 100, 1),
        "risk_distribution": risk_distribution,
        "probability_histogram": bins,
        "dynamics": dynamics,
        "recent_evaluations": recent
    }


# Скоринг
@marshrutizator.post("/scoring/predict")
# Оценка риска дефолта для одного клиента
def otsenit_odnogo_klienta(data: Dict[str, Any]):
    conn = podklyuchenie_k_bd()
    cursor = conn.cursor()
    cursor.execute("SELECT key, value FROM settings")
    settings = dict(cursor.fetchall())

    threshold_low = float(settings.get("threshold_low", 0.20))
    threshold_high = float(settings.get("threshold_high", 0.45))
    model_name = data.get("model_name") or settings.get("primary_model", "CatBoostClassifier")

    result = otsenshik.podschitat_defolt_klienta(
        data,
        model_name=model_name,
        threshold_low=threshold_low,
        threshold_high=threshold_high
    )

    app_id = f"APP-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
    borrower_name = data.get("borrower_name") or f"Заёмщик #{uuid.uuid4().hex[:5].upper()}"

    cursor.execute("""
    INSERT INTO evaluations (
        application_id, created_at, borrower_name, limit_bal, age, sex,
        education, marriage, default_probability, risk_category, model_used,
        input_data_json, shap_factors_json, decision_notes
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        app_id,
        datetime.now().isoformat(),
        borrower_name,
        float(data.get("LIMIT_BAL", 50000)),
        int(data.get("AGE", 30)),
        int(data.get("SEX", 1)),
        int(data.get("EDUCATION", 2)),
        int(data.get("MARRIAGE", 2)),
        result["default_probability"],
        result["risk_category"],
        result["model_used"],
        json.dumps(data),
        json.dumps(result["shap_factors"], ensure_ascii=False),
        result["recommendation"]
    ))
    eval_id = cursor.lastrowid
    conn.commit()
    conn.close()

    result["id"] = eval_id
    result["application_id"] = app_id
    result["borrower_name"] = borrower_name
    return result


@marshrutizator.post("/scoring/batch")
# Массовая проверка клиентов из CSV-файла
async def otsenit_spisok_klientov(file: UploadFile = File(...), model_name: Optional[str] = Form(None)):
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Разрешены только файлы формата CSV")

    content = await file.read()
    try:
        df = pd.read_csv(io.BytesIO(content))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Ошибка чтения CSV: {str(e)}")

    conn = podklyuchenie_k_bd()
    cursor = conn.cursor()
    cursor.execute("SELECT key, value FROM settings")
    settings = dict(cursor.fetchall())
    conn.close()

    threshold_low = float(settings.get("threshold_low", 0.20))
    threshold_high = float(settings.get("threshold_high", 0.45))
    target_model = model_name or settings.get("primary_model", "CatBoostClassifier")

    results, summary, scored_df = otsenshik.paketnaya_otsenka_klientov(
        df,
        model_name=target_model,
        threshold_low=threshold_low,
        threshold_high=threshold_high
    )

    batch_id = str(uuid.uuid4())
    BATCH_CACHE[batch_id] = scored_df

    # Сохраняем первые 10 записей пакета в историю
    conn = podklyuchenie_k_bd()
    cursor = conn.cursor()
    now_str = datetime.now().isoformat()
    for item in results[:10]:
        app_id = f"BATCH-{batch_id[:6]}-{item['row_index']}"
        cursor.execute("""
        INSERT INTO evaluations (
            application_id, created_at, borrower_name, limit_bal, age, sex,
            education, marriage, default_probability, risk_category, model_used,
            input_data_json, shap_factors_json, decision_notes
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            app_id, now_str, f"Пакетный заёмщик #{item['client_id']}",
            float(item.get("limit_bal", 50000)), int(item.get("age", 30)), 1, 2, 2,
            item["default_probability"], item["risk_category"], target_model,
            json.dumps({"source": "batch_upload", "client_id": item["client_id"]}),
            json.dumps([]), item["recommendation"]
        ))
    conn.commit()
    conn.close()

    return {
        "batch_id": batch_id,
        "summary": summary,
        "preview": results[:15],
        "total_evaluated": len(results)
    }


@marshrutizator.get("/scoring/download-batch/{batch_id}")
# Скачивание готового отчёта по пакетной проверке
def skachat_otchet_paketa(batch_id: str):
    if batch_id not in BATCH_CACHE:
        raise HTTPException(status_code=404, detail="Результат массовой оценки не найден или устарел")

    df = BATCH_CACHE[batch_id]
    csv_buf = io.StringIO()
    df.to_csv(csv_buf, index=False)

    return Response(
        content=csv_buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=VEYRA_Batch_Scoring_{batch_id[:8]}.csv"}
    )


@marshrutizator.get("/scoring/template")
# Скачивание примера CSV-шаблона для загрузки
def skachat_shablon_csv():
    sample_data = [
        {"ID": 1, "LIMIT_BAL": 150000, "SEX": 2, "EDUCATION": 2, "MARRIAGE": 1, "AGE": 34, "PAY_0": 0, "PAY_2": 0, "PAY_3": 0, "PAY_4": 0, "PAY_5": 0, "PAY_6": 0, "BILL_AMT1": 25000, "BILL_AMT2": 24000, "BILL_AMT3": 23000, "BILL_AMT4": 22000, "BILL_AMT5": 21000, "BILL_AMT6": 20000, "PAY_AMT1": 2500, "PAY_AMT2": 2500, "PAY_AMT3": 2500, "PAY_AMT4": 2500, "PAY_AMT5": 2500, "PAY_AMT6": 2500},
        {"ID": 2, "LIMIT_BAL": 50000, "SEX": 1, "EDUCATION": 1, "MARRIAGE": 2, "AGE": 26, "PAY_0": 2, "PAY_2": 2, "PAY_3": 1, "PAY_4": 0, "PAY_5": 0, "PAY_6": 0, "BILL_AMT1": 48000, "BILL_AMT2": 47000, "BILL_AMT3": 45000, "BILL_AMT4": 42000, "BILL_AMT5": 39000, "BILL_AMT6": 38000, "PAY_AMT1": 1000, "PAY_AMT2": 1000, "PAY_AMT3": 1000, "PAY_AMT4": 1500, "PAY_AMT5": 1500, "PAY_AMT6": 1500},
        {"ID": 3, "LIMIT_BAL": 300000, "SEX": 2, "EDUCATION": 1, "MARRIAGE": 2, "AGE": 45, "PAY_0": -1, "PAY_2": -1, "PAY_3": -1, "PAY_4": -1, "PAY_5": -1, "PAY_6": -1, "BILL_AMT1": 12000, "BILL_AMT2": 8000, "BILL_AMT3": 15000, "BILL_AMT4": 9000, "BILL_AMT5": 11000, "BILL_AMT6": 7000, "PAY_AMT1": 12000, "PAY_AMT2": 8000, "PAY_AMT3": 15000, "PAY_AMT4": 9000, "PAY_AMT5": 11000, "PAY_AMT6": 7000},
        {"ID": 4, "LIMIT_BAL": 80000, "SEX": 1, "EDUCATION": 3, "MARRIAGE": 1, "AGE": 52, "PAY_0": 1, "PAY_2": 0, "PAY_3": 0, "PAY_4": 0, "PAY_5": 0, "PAY_6": 0, "BILL_AMT1": 71000, "BILL_AMT2": 72000, "BILL_AMT3": 70000, "BILL_AMT4": 68000, "BILL_AMT5": 65000, "BILL_AMT6": 62000, "PAY_AMT1": 3500, "PAY_AMT2": 3500, "PAY_AMT3": 3500, "PAY_AMT4": 3000, "PAY_AMT5": 3000, "PAY_AMT6": 3000},
        {"ID": 5, "LIMIT_BAL": 20000, "SEX": 2, "EDUCATION": 2, "MARRIAGE": 2, "AGE": 23, "PAY_0": 3, "PAY_2": 3, "PAY_3": 2, "PAY_4": 2, "PAY_5": 0, "PAY_6": 0, "BILL_AMT1": 19500, "BILL_AMT2": 19200, "BILL_AMT3": 18800, "BILL_AMT4": 18500, "BILL_AMT5": 18000, "BILL_AMT6": 17500, "PAY_AMT1": 500, "PAY_AMT2": 500, "PAY_AMT3": 500, "PAY_AMT4": 1000, "PAY_AMT5": 1000, "PAY_AMT6": 1000}
    ]
    df = pd.DataFrame(sample_data)
    csv_buf = io.StringIO()
    df.to_csv(csv_buf, index=False)

    return Response(
        content=csv_buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=VEYRA_Borrowers_Template.csv"}
    )


# Аналитика моделей
@marshrutizator.get("/models/analytics")
# Получение метрик и графиков сравнения ML-моделей
def analitika_modeley():
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    metrics_dir = os.path.join(base_dir, "artifacts", "metrics")

    def prochitat_json_bezopasno(name: str, default=None):
        path = os.path.join(metrics_dir, name)
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        return default if default is not None else {}

    metrics = prochitat_json_bezopasno("metrics_comparison.json", {})
    roc = prochitat_json_bezopasno("roc_curves.json", {})
    cm = prochitat_json_bezopasno("confusion_matrices.json", {})
    dataset_info = prochitat_json_bezopasno("dataset_info.json", {})
    global_shap = prochitat_json_bezopasno("global_shap.json", [])

    for item in global_shap:
        item["name"] = FEATURE_LABELS_RU.get(item["feature"], item["feature"])

    return {
        "models": list(metrics.values()),
        "roc_curves": roc,
        "confusion_matrices": cm,
        "dataset_info": dataset_info,
        "global_shap": global_shap[:15],
        "primary_model": "CatBoostClassifier",
        "primary_reason": "CatBoostClassifier превосходит сравниваемые алгоритмы по дискриминирующей способности (ROC-AUC 0.7782) и обеспечивает высокую полноту (Recall 62.09%) выявления дефолтных заёмщиков при оптимальной балансировке классов."
    }


# История оценок
@marshrutizator.get("/history")
# Получение списка прошлых проверок клиентов
def istoriya_otsenok(
    search: Optional[str] = None,
    risk: Optional[str] = None,
    limit: int = 50,
    offset: int = 0
):
    conn = podklyuchenie_k_bd()
    cursor = conn.cursor()

    query = "SELECT * FROM evaluations WHERE 1=1"
    params = []

    if search:
        query += " AND (application_id LIKE ? OR borrower_name LIKE ?)"
        s = f"%{search}%"
        params.extend([s, s])

    if risk and risk != "Все":
        query += " AND risk_category = ?"
        params.append(risk)

    count_query = query.replace("SELECT *", "SELECT COUNT(*)")
    cursor.execute(count_query, params)
    total_count = cursor.fetchone()[0]

    query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])
    cursor.execute(query, params)
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()

    for r in rows:
        try:
            r["shap_factors"] = json.loads(r["shap_factors_json"])
        except Exception:
            r["shap_factors"] = []
        try:
            r["input_data"] = json.loads(r["input_data_json"])
        except Exception:
            r["input_data"] = {}
        r["default_percentage"] = round(r["default_probability"] * 100, 1)

    return {
        "total": total_count,
        "limit": limit,
        "offset": offset,
        "items": rows
    }


@marshrutizator.get("/history/{eval_id}")
# Получение подробной карточки одной проверки
def podrobnosti_otsenki(eval_id: int):
    conn = podklyuchenie_k_bd()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM evaluations WHERE id = ?", (eval_id,))
    row = cursor.fetchone()
    conn.close()

    if not row:
        raise HTTPException(status_code=404, detail="Оценка не найдена")

    item = dict(row)
    item["shap_factors"] = json.loads(item["shap_factors_json"]) if item["shap_factors_json"] else []
    item["input_data"] = json.loads(item["input_data_json"]) if item["input_data_json"] else {}
    item["default_percentage"] = round(item["default_probability"] * 100, 2)
    return item


@marshrutizator.get("/history/export/csv")
# Выгрузка всей истории проверок в CSV
def eksport_istorii_csv():
    conn = podklyuchenie_k_bd()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT application_id, created_at, borrower_name, limit_bal, age,
           default_probability, risk_category, model_used, decision_notes
    FROM evaluations ORDER BY created_at DESC
    """)
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()

    df = pd.DataFrame(rows)
    csv_buf = io.StringIO()
    df.to_csv(csv_buf, index=False)

    return Response(
        content=csv_buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=VEYRA_Scoring_History_{datetime.now().strftime('%Y%m%d')}.csv"}
    )


# База знаний (RAG)
@marshrutizator.get("/rag/documents")
# Список всех загруженных документов в базе знаний
def spisok_dokumentov_bazy():
    return poiskovik.spisok_dokumentov()


@marshrutizator.post("/rag/upload")
# Загрузка нового документа (PDF/DOCX/TXT) в базу знаний
async def zagruzit_dokument(file: UploadFile = File(...)):
    ext = file.filename.split(".")[-1].lower()
    if ext not in ["pdf", "docx", "doc", "txt", "md"]:
        raise HTTPException(status_code=400, detail="Формат файла не поддерживается (разрешены PDF, DOCX, TXT)")

    save_path = os.path.join(DOCS_DIR, file.filename)
    content = await file.read()
    with open(save_path, "wb") as f:
        f.write(content)

    doc_info = poiskovik.dobavit_dokument_v_bazu(file.filename, save_path, ext)
    return doc_info


@marshrutizator.delete("/rag/documents/{doc_id}")
# Удаление документа из базы знаний
def udalit_dokument_iz_bazy(doc_id: int):
    poiskovik.udalit_dokument(doc_id)
    return {"status": "success", "deleted_id": doc_id}


@marshrutizator.post("/rag/query")
# Поиск по базе знаний
def poisk_v_baze_znaniy(query_data: Dict[str, Any]):
    text = query_data.get("query", "")
    top_k = int(query_data.get("top_k", 3))
    results = poiskovik.naiti_pohozhie_fragmenty(text, top_k=top_k)
    return {"query": text, "results": results, "count": len(results)}


# Чат ассистента
SMALL_TALK_PATTERNS = (
    "привет", "здравствуй", "добрый день", "добрый вечер", "доброе утро",
    "как дела", "как ты", "как сам", "как настроение", "что нового",
    "кто ты", "что умеешь", "что ты умеешь", "расскажи о себе",
    "спасибо", "благодарю", "пока", "до свидания", "спокойной ночи",
    "анекдот", "шутк", "поболтаем", "поговорим"
)

DOMAIN_KEYWORDS = (
    "риск", "дефолт", "кредит", "заёмщик", "заемщик", "скоринг", "shap",
    "catboost", "random forest", "регресс", "базель", "basel", "просроч",
    "лимит", "модел", "метрик", "roc", "auc", "recall", "precision",
    "документ", "баз", "rag", "анализ", "заявк", "андеррайтинг", "pd", "lgd"
)


# Проверка, нужно ли искать ответ в документах базы знаний
def _nuzhen_li_poisk_po_baze(text: str, ml_context: Optional[Dict[str, Any]]) -> bool:
    q = (text or "").strip().lower()
    if not q:
        return False
    if ml_context:
        return True
    if any(kw in q for kw in DOMAIN_KEYWORDS):
        return True
    if any(pat in q for pat in SMALL_TALK_PATTERNS):
        return False
    if len(q.split()) <= 3:
        return False
    return True


@marshrutizator.post("/ai/chat")
# Чат с ИИ-ассистентом
async def chat_s_assistentom(data: Dict[str, Any]):
    messages = data.get("messages", [])
    ml_context = data.get("ml_context")
    model_name = data.get("model_name")

    rag_context = []
    if messages:
        last_msg = messages[-1].get("content", "")
        if _nuzhen_li_poisk_po_baze(last_msg, ml_context):
            rag_context = poiskovik.naiti_pohozhie_fragmenty(last_msg, top_k=2)

    return await servis_ii.sgenerirovat_otvet_ii(
        messages=messages,
        ml_context=ml_context,
        rag_context=rag_context,
        model_name=model_name
    )


# Статус и настройки системы
@marshrutizator.get("/system/status")
# Проверка состояния сервера, базы данных и моделей
async def status_sistemy():
    ollama_health = await servis_ii.proverit_dostupnost_ii()
    eval_count = 0
    doc_count = 0
    db_online = True
    db_error = None
    try:
        conn = podklyuchenie_k_bd()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM evaluations")
        eval_count = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM documents")
        doc_count = cursor.fetchone()[0]
        conn.close()
    except Exception as e:
        db_online = False
        db_error = str(e)

    return {
        "status": "online" if db_online else "degraded",
        "app_name": "VEYRA Risk Analytics",
        "version": "1.0.0",
        "models_loaded": list(otsenshik.models.keys()),
        "evaluations_count": eval_count,
        "rag_documents_count": doc_count,
        "database": {
            "is_online": db_online,
            "path": DB_PATH,
            "error": db_error
        },
        "ollama": ollama_health
    }


@marshrutizator.get("/settings")
# Чтение настроек системы из базы
def poluchit_nastroiki():
    conn = podklyuchenie_k_bd()
    cursor = conn.cursor()
    cursor.execute("SELECT key, value FROM settings")
    settings = dict(cursor.fetchall())
    conn.close()
    return settings


@marshrutizator.post("/settings")
# Сохранение новых настроек системы
def sohranit_nastroiki(data: Dict[str, str]):
    conn = podklyuchenie_k_bd()
    cursor = conn.cursor()
    for k, v in data.items():
        cursor.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (k, str(v)))
    conn.commit()
    conn.close()
    return {"status": "success", "updated": data}
