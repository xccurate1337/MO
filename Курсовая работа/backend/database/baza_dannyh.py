import sqlite3
import json
import os
from datetime import datetime

DB_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "data"))
os.makedirs(DB_DIR, exist_ok=True)
DB_PATH = os.path.join(DB_DIR, "veyra.db")


# Подключение к базе данных SQLite
def podklyuchenie_k_bd() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    return conn


# Создание таблиц в базе данных при первом запуске
def sozdat_tablicy_bd():
    conn = podklyuchenie_k_bd()
    cursor = conn.cursor()

    # Создание основных таблиц
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS evaluations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        application_id TEXT UNIQUE NOT NULL,
        created_at TEXT NOT NULL,
        borrower_name TEXT NOT NULL,
        limit_bal REAL NOT NULL,
        age INTEGER NOT NULL,
        sex INTEGER NOT NULL,
        education INTEGER NOT NULL,
        marriage INTEGER NOT NULL,
        default_probability REAL NOT NULL,
        risk_category TEXT NOT NULL,
        model_used TEXT NOT NULL,
        input_data_json TEXT NOT NULL,
        shap_factors_json TEXT NOT NULL,
        decision_notes TEXT
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS documents (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        filename TEXT NOT NULL,
        file_type TEXT NOT NULL,
        file_size INTEGER NOT NULL,
        uploaded_at TEXT NOT NULL,
        total_chunks INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'indexed'
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS document_chunks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        document_id INTEGER NOT NULL,
        chunk_index INTEGER NOT NULL,
        content TEXT NOT NULL,
        embedding_json TEXT,
        FOREIGN KEY (document_id) REFERENCES documents (id) ON DELETE CASCADE
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    );
    """)

    # Настройки по умолчанию
    default_settings = {
        "threshold_low": "0.20",
        "threshold_high": "0.45",
        "primary_model": "CatBoostClassifier",
        "ollama_url": os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434"),
        "ollama_model": os.environ.get("OLLAMA_MODEL", "qwen2.5:1.5b"),
        "rag_top_k": "3"
    }
    for k, v in default_settings.items():
        cursor.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (k, v))

    conn.commit()
    conn.close()

    zapolnit_testovuyu_istoriyu()


# Заполнение истории тестовыми заявками, если база пустая
def zapolnit_testovuyu_istoriyu():
    """Заполняет историю тестовыми заявками при пустой таблице evaluations."""
    conn = podklyuchenie_k_bd()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM evaluations")
    count = cursor.fetchone()[0]

    if count == 0:
        print("Seeding initial realistic credit applications into database...")
        test_csv = os.path.join(DB_DIR, "processed", "sample_test_clients.csv")
        if os.path.exists(test_csv):
            import pandas as pd
            import random

            df = pd.read_csv(test_csv).head(25)
            now = datetime.now()

            for idx, row in df.iterrows():
                app_id = f"NB-{20260000 + idx + 1}"
                client_id = f"Заёмщик #{10420 + idx * 7}"

                max_delay = int(row.get("MAX_DELAY", 0))
                util = float(row.get("UTILIZATION_RATE", 0.3))

                prob = 0.08 + (0.22 if max_delay > 0 else 0.0) + (max_delay * 0.12) + (util * 0.15)
                prob = max(0.04, min(0.92, prob + random.uniform(-0.04, 0.04)))

                if prob < 0.20:
                    risk = "Низкий"
                elif prob < 0.45:
                    risk = "Средний"
                else:
                    risk = "Высокий"

                input_data = row.to_dict()
                shap_factors = [
                    {"feature": "PAY_0", "impact": round((max_delay - 0.2) * 0.18, 4), "name": "Статус платежа (последний месяц)"},
                    {"feature": "UTILIZATION_RATE", "impact": round((util - 0.4) * 0.12, 4), "name": "Утилизация кредитного лимита"},
                    {"feature": "LIMIT_BAL", "impact": round(-0.06 if row["LIMIT_BAL"] > 150000 else 0.04, 4), "name": "Размер кредитного лимита"},
                    {"feature": "MAX_DELAY", "impact": round(max_delay * 0.08, 4), "name": "Максимальная просрочка за 6 мес"},
                    {"feature": "AGE", "impact": round(-0.02 if row["AGE"] > 30 else 0.02, 4), "name": "Возраст заёмщика"}
                ]

                notes = (
                    "Рекомендовано одобрение на стандартных условиях." if risk == "Низкий" else
                    "Требуется подтверждение дополнительного дохода или поручительство." if risk == "Средний" else
                    "Высокий риск дефолта в связи с систематическими задержками платежей."
                )

                days_ago = (25 - idx) * 0.5
                created_at = (now - pd.Timedelta(days=days_ago)).isoformat()

                cursor.execute("""
                INSERT INTO evaluations (
                    application_id, created_at, borrower_name, limit_bal, age, sex,
                    education, marriage, default_probability, risk_category, model_used,
                    input_data_json, shap_factors_json, decision_notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    app_id, created_at, client_id, float(row["LIMIT_BAL"]), int(row["AGE"]),
                    int(row["SEX"]), int(row["EDUCATION"]), int(row["MARRIAGE"]),
                    round(prob, 4), risk, "CatBoostClassifier",
                    json.dumps(input_data), json.dumps(shap_factors, ensure_ascii=False), notes
                ))
            conn.commit()
            print("Seeded 25 applications.")
    conn.close()


if __name__ == "__main__":
    sozdat_tablicy_bd()
