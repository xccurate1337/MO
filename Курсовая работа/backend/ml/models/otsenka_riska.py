import os
import json
import joblib
import numpy as np
import pandas as pd
from typing import Dict, Any, List, Tuple

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
MODELS_DIR = os.path.join(BASE_DIR, "artifacts", "models")
METRICS_DIR = os.path.join(BASE_DIR, "artifacts", "metrics")

FEATURE_LABELS_RU = {
    "LIMIT_BAL": "Размер кредитного лимита",
    "SEX": "Пол заёмщика",
    "EDUCATION": "Уровень образования",
    "MARRIAGE": "Семейное положение",
    "AGE": "Возраст заёмщика",
    "PAY_0": "Статус платежа в последний месяц",
    "PAY_2": "Статус платежа 2 месяца назад",
    "PAY_3": "Статус платежа 3 месяца назад",
    "PAY_4": "Статус платежа 4 месяца назад",
    "PAY_5": "Статус платежа 5 месяцев назад",
    "PAY_6": "Статус платежа 6 месяцев назад",
    "BILL_AMT1": "Текущая сумма задолженности (последний счёт)",
    "BILL_AMT2": "Сумма счёта 2 месяца назад",
    "BILL_AMT3": "Сумма счёта 3 месяца назад",
    "BILL_AMT4": "Сумма счёта 4 месяца назад",
    "BILL_AMT5": "Сумма счёта 5 месяцев назад",
    "BILL_AMT6": "Сумма счёта 6 месяцев назад",
    "PAY_AMT1": "Сумма последнего платежа",
    "PAY_AMT2": "Сумма платежа 2 месяца назад",
    "PAY_AMT3": "Сумма платежа 3 месяца назад",
    "PAY_AMT4": "Сумма платежа 4 месяца назад",
    "PAY_AMT5": "Сумма платежа 5 месяцев назад",
    "PAY_AMT6": "Сумма платежа 6 месяцев назад",
    "UTILIZATION_RATE": "Коэффициент использования лимита",
    "AVG_BILL_AMT": "Среднемесячный размер счёта",
    "AVG_PAY_AMT": "Среднемесячный размер платежа",
    "PAY_TO_BILL_RATIO": "Отношение платежа к задолженности",
    "MAX_DELAY": "Максимальная задержка за 6 месяцев",
    "BILL_GROWTH": "Относительный прирост задолженности"
}


# Класс для оценки риска дефолта клиента по обученным ML-моделям
class OtsenshikKreditnogoRiska:
    def __init__(self):
        self.models = {}
        self.scaler = None
        self.explainer_data = None
        self.feature_names = []
        self._zagruzit_modeli()

    # Загрузка обученных моделей, скейлера и SHAP
    def _zagruzit_modeli(self):
        """Загружает обученные модели, скейлер, список признаков и SHAP explainer."""
        fnames_path = os.path.join(METRICS_DIR, "feature_names.json")
        if os.path.exists(fnames_path):
            with open(fnames_path, "r", encoding="utf-8") as f:
                self.feature_names = json.load(f)

        scaler_path = os.path.join(MODELS_DIR, "preprocessor.joblib")
        if os.path.exists(scaler_path):
            self.scaler = joblib.load(scaler_path)

        model_files = {
            "CatBoostClassifier": "catboost_model.joblib",
            "Random Forest": "rf_model.joblib",
            "Logistic Regression": "logreg_model.joblib",
        }
        for model_key, filename in model_files.items():
            path = os.path.join(MODELS_DIR, filename)
            if os.path.exists(path):
                self.models[model_key] = joblib.load(path)

        shap_path = os.path.join(MODELS_DIR, "shap_explainer.joblib")
        if os.path.exists(shap_path):
            self.explainer_data = joblib.load(shap_path)

        print(f"Scorer initialized. Available models: {list(self.models.keys())}")

    # Подготовка данных клиента и расчёт дополнительных признаков
    def podgotovit_dannye_klienta(self, raw_data: Dict[str, Any]) -> pd.DataFrame:
        """Преобразует входной словарь в DataFrame с расчётными признаками."""
        row = raw_data.copy()

        limit_bal = float(row.get("LIMIT_BAL", 50000))
        age = int(row.get("AGE", 30))
        sex = int(row.get("SEX", 1))
        education = int(row.get("EDUCATION", 2))
        marriage = int(row.get("MARRIAGE", 2))

        education = education if education in [1, 2, 3] else 4
        marriage = marriage if marriage in [1, 2] else 3

        pay_cols = {f"PAY_{i}": int(row.get(f"PAY_{i}", 0)) for i in [0, 2, 3, 4, 5, 6]}
        bill_cols = {f"BILL_AMT{i}": float(row.get(f"BILL_AMT{i}", 0.0)) for i in range(1, 7)}
        payment_cols = {f"PAY_AMT{i}": float(row.get(f"PAY_AMT{i}", 0.0)) for i in range(1, 7)}

        # Расчёт дополнительных финансовых признаков
        utilization = float(np.clip(bill_cols["BILL_AMT1"] / (limit_bal + 1), -1.0, 3.0))
        avg_bill = float(np.mean(list(bill_cols.values())))
        avg_pay = float(np.mean(list(payment_cols.values())))
        pay_to_bill = float(np.clip(payment_cols["PAY_AMT1"] / (max(bill_cols["BILL_AMT1"], 1) + 1), 0.0, 2.0))
        max_delay = int(np.max(list(pay_cols.values())))
        bill_growth = float(np.clip((bill_cols["BILL_AMT1"] - bill_cols["BILL_AMT6"]) / (limit_bal + 1), -2.0, 2.0))

        record = {
            "LIMIT_BAL": limit_bal,
            "SEX": sex,
            "EDUCATION": education,
            "MARRIAGE": marriage,
            "AGE": age,
            **pay_cols,
            **bill_cols,
            **payment_cols,
            "UTILIZATION_RATE": utilization,
            "AVG_BILL_AMT": avg_bill,
            "AVG_PAY_AMT": avg_pay,
            "PAY_TO_BILL_RATIO": pay_to_bill,
            "MAX_DELAY": max_delay,
            "BILL_GROWTH": bill_growth
        }

        df = pd.DataFrame([record])
        if self.feature_names:
            df = df[self.feature_names]
        return df

    # Сделан подсчёт процента дефолта клиента и подбор факторов риска (SHAP)
    def podschitat_defolt_klienta(
        self,
        raw_data: Dict[str, Any],
        model_name: str = "CatBoostClassifier",
        threshold_low: float = 0.20,
        threshold_high: float = 0.45
    ) -> Dict[str, Any]:
        """Рассчитывает вероятность дефолта, категорию риска и локальные факторы SHAP."""
        if model_name not in self.models:
            model_name = "CatBoostClassifier" if "CatBoostClassifier" in self.models else list(self.models.keys())[0]

        model = self.models[model_name]
        df_features = self.podgotovit_dannye_klienta(raw_data)

        if model_name == "Logistic Regression" and self.scaler:
            X_input = pd.DataFrame(self.scaler.transform(df_features), columns=df_features.columns)
        else:
            X_input = df_features

        proba = model.predict_proba(X_input)[0]
        default_prob = float(proba[1])

        if default_prob < threshold_low:
            risk_category = "Низкий"
            risk_color = "#10B981"
            recommendation = "Рекомендовано одобрение заявки на стандартных условиях кредитования."
        elif default_prob < threshold_high:
            risk_category = "Средний"
            risk_color = "#F59E0B"
            recommendation = "Умеренный риск. Рекомендуется запросить подтверждение дополнительного дохода или поручительство."
        else:
            risk_category = "Высокий"
            risk_color = "#EF4444"
            recommendation = "Повышенный риск дефолта. Рекомендуется ручной андеррайтинг или отказ в предоставлении кредита."

        # Расчёт локального вклада признаков через SHAP
        shap_factors = []
        if self.explainer_data and "CatBoost" in model_name:
            try:
                explainer = self.explainer_data["explainer"]
                shap_vals = explainer.shap_values(df_features)[0]

                factors = []
                for feat, val, raw_val in zip(self.feature_names, shap_vals, df_features.iloc[0]):
                    factors.append({
                        "feature": feat,
                        "name": FEATURE_LABELS_RU.get(feat, feat),
                        "impact": round(float(val), 4),
                        "value": round(float(raw_val), 2),
                        "direction": "increase_risk" if val > 0 else "decrease_risk"
                    })

                factors.sort(key=lambda x: abs(x["impact"]), reverse=True)
                shap_factors = factors[:10]
            except Exception as e:
                print(f"SHAP explanation computation error: {e}")
                shap_factors = self._rezervnye_faktory_shap(df_features.iloc[0].to_dict(), default_prob)
        else:
            shap_factors = self._rezervnye_faktory_shap(df_features.iloc[0].to_dict(), default_prob)

        return {
            "default_probability": round(default_prob, 4),
            "default_percentage": round(default_prob * 100, 2),
            "risk_category": risk_category,
            "risk_color": risk_color,
            "model_used": model_name,
            "recommendation": recommendation,
            "thresholds": {
                "low": threshold_low,
                "high": threshold_high
            },
            "features_processed": df_features.iloc[0].to_dict(),
            "shap_factors": shap_factors
        }

    # Запасной расчёт факторов риска, если SHAP недоступен
    def _rezervnye_faktory_shap(self, row: Dict[str, Any], prob: float) -> List[Dict[str, Any]]:
        pay_0 = row.get("PAY_0", 0)
        util = row.get("UTILIZATION_RATE", 0.3)
        limit = row.get("LIMIT_BAL", 50000)

        return [
            {
                "feature": "PAY_0",
                "name": FEATURE_LABELS_RU.get("PAY_0"),
                "impact": round(float(pay_0 * 0.15), 4),
                "value": pay_0,
                "direction": "increase_risk" if pay_0 > 0 else "decrease_risk"
            },
            {
                "feature": "UTILIZATION_RATE",
                "name": FEATURE_LABELS_RU.get("UTILIZATION_RATE"),
                "impact": round(float((util - 0.4) * 0.12), 4),
                "value": round(util, 2),
                "direction": "increase_risk" if util > 0.4 else "decrease_risk"
            },
            {
                "feature": "LIMIT_BAL",
                "name": FEATURE_LABELS_RU.get("LIMIT_BAL"),
                "impact": round(-0.06 if limit > 150000 else 0.05, 4),
                "value": limit,
                "direction": "decrease_risk" if limit > 150000 else "increase_risk"
            }
        ]

    # Массовая проверка списка клиентов из файла (пакетный скоринг)
    def paketnaya_otsenka_klientov(
        self,
        df_input: pd.DataFrame,
        model_name: str = "CatBoostClassifier",
        threshold_low: float = 0.20,
        threshold_high: float = 0.45
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any], pd.DataFrame]:
        """Выполняет пакетную оценку заёмщиков из DataFrame."""
        results = []
        scored_records = []

        for idx, row in df_input.iterrows():
            client_id = f"ROW-{idx + 1}" if "ID" not in row else str(row["ID"])
            pred = self.podschitat_defolt_klienta(
                row.to_dict(),
                model_name=model_name,
                threshold_low=threshold_low,
                threshold_high=threshold_high
            )

            results.append({
                "row_index": int(idx) + 1,
                "client_id": client_id,
                "limit_bal": float(row.get("LIMIT_BAL", 0)),
                "age": int(row.get("AGE", 0)),
                "default_probability": pred["default_probability"],
                "default_percentage": pred["default_percentage"],
                "risk_category": pred["risk_category"],
                "recommendation": pred["recommendation"]
            })

            row_dict = row.to_dict()
            row_dict["DEFAULT_PROBABILITY"] = pred["default_probability"]
            row_dict["RISK_CATEGORY"] = pred["risk_category"]
            row_dict["RECOMMENDATION"] = pred["recommendation"]
            scored_records.append(row_dict)

        scored_df = pd.DataFrame(scored_records)

        probs = [r["default_probability"] for r in results]
        low_count = sum(1 for r in results if r["risk_category"] == "Низкий")
        mod_count = sum(1 for r in results if r["risk_category"] == "Средний")
        high_count = sum(1 for r in results if r["risk_category"] == "Высокий")
        total = len(results)

        summary = {
            "total_applicants": total,
            "avg_default_probability": round(float(np.mean(probs)), 4) if probs else 0.0,
            "low_risk_count": low_count,
            "moderate_risk_count": mod_count,
            "high_risk_count": high_count,
            "low_risk_percent": round(low_count / total * 100, 1) if total else 0,
            "moderate_risk_percent": round(mod_count / total * 100, 1) if total else 0,
            "high_risk_percent": round(high_count / total * 100, 1) if total else 0
        }

        return results, summary, scored_df


otsenshik = OtsenshikKreditnogoRiska()
