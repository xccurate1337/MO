import os
import sys

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from fastapi.testclient import TestClient
from backend.main import app
from backend.rag.rag_engine import rag_engine

client = TestClient(app)


def test_system_status():
    response = client.get("/api/system/status")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "online"
    assert "CatBoostClassifier" in data["models_loaded"]


def test_dashboard_stats():
    response = client.get("/api/dashboard/stats")
    assert response.status_code == 200
    data = response.json()
    assert "total_count" in data
    assert "risk_distribution" in data
    assert len(data["risk_distribution"]) == 3


def test_model_analytics():
    response = client.get("/api/models/analytics")
    assert response.status_code == 200
    data = response.json()
    assert len(data["models"]) >= 3
    assert "roc_curves" in data
    assert "global_shap" in data


def test_single_scoring():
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


def test_rag_search():
    results = rag_engine.query("Базель дефолт риск", top_k=2)
    assert len(results) > 0
    assert "credit_risk_regulations_basel.txt" in [r["filename"] for r in results]


def test_history_list():
    response = client.get("/api/history?limit=10")
    assert response.status_code == 200
    data = response.json()
    assert "total" in data
    assert len(data["items"]) > 0


if __name__ == "__main__":
    print("Running quick test suite...")
    test_system_status()
    print("[OK] test_system_status passed")
    test_dashboard_stats()
    print("[OK] test_dashboard_stats passed")
    test_model_analytics()
    print("[OK] test_model_analytics passed")
    test_single_scoring()
    print("[OK] test_single_scoring passed")
    test_rag_search()
    print("[OK] test_rag_search passed")
    test_history_list()
    print("[OK] test_history_list passed")
    print("All backend tests PASSED!")
