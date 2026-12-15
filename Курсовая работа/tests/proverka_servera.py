import os
import sys

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from fastapi.testclient import TestClient
from backend.main import app
from backend.rag.poisk_po_dokumentam import poiskovik

client = TestClient(app)


# Проверка статуса сервера и загрузки моделей
def test_status_sistemy():
    response = client.get("/api/system/status")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "online"
    assert "CatBoostClassifier" in data["models_loaded"]


# Проверка статистики дашборда
def test_statistika_dashborda():
    response = client.get("/api/dashboard/stats")
    assert response.status_code == 200
    data = response.json()
    assert "total_count" in data
    assert "risk_distribution" in data
    assert len(data["risk_distribution"]) == 3


# Проверка аналитики и метрик моделей
def test_analitika_modeley():
    response = client.get("/api/models/analytics")
    assert response.status_code == 200
    data = response.json()
    assert len(data["models"]) >= 3
    assert "roc_curves" in data
    assert "global_shap" in data


# Проверка расчёта процента дефолта для одного клиента
def test_otsenka_odnogo_klienta():
    payload = {
        "borrower_name": "Тестовый Заёмщик",
        "LIMIT_BAL": 120000,
        "AGE": 35,
        "SEX": 1,
        "EDUCATION": 2,
        "MARRIAGE": 1,
        "PAY_0": 0,
        "PAY_2": 0,
        "PAY_3": 0,
        "BILL_AMT1": 35000,
        "PAY_AMT1": 3000
    }
    response = client.post("/api/scoring/predict", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "default_probability" in data
    assert 0.0 <= data["default_probability"] <= 1.0
    assert data["risk_category"] in ["Низкий", "Средний", "Высокий"]
    assert len(data["shap_factors"]) > 0


# Проверка поиска по базе знаний (RAG)
def test_poisk_po_baze_znaniy():
    results = poiskovik.naiti_pohozhie_fragmenty("Базель дефолт риск", top_k=2)
    assert len(results) > 0
    assert "credit_risk_regulations_basel.txt" in [r["filename"] for r in results]


# Проверка списка истории оценок
def test_istoriya_otsenok():
    response = client.get("/api/history?limit=10")
    assert response.status_code == 200
    data = response.json()
    assert "total" in data
    assert len(data["items"]) > 0


if __name__ == "__main__":
    print("Running quick test suite...")
    test_status_sistemy()
    print("[OK] test_status_sistemy passed")
    test_statistika_dashborda()
    print("[OK] test_statistika_dashborda passed")
    test_analitika_modeley()
    print("[OK] test_analitika_modeley passed")
    test_otsenka_odnogo_klienta()
    print("[OK] test_otsenka_odnogo_klienta passed")
    test_poisk_po_baze_znaniy()
    print("[OK] test_poisk_po_baze_znaniy passed")
    test_istoriya_otsenok()
    print("[OK] test_istoriya_otsenok passed")
    print("All backend tests PASSED!")
