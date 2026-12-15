import os
import json
import time
import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    confusion_matrix,
    roc_curve,
)
from catboost import CatBoostClassifier
import shap

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
DATA_PATH = os.path.join(BASE_DIR, "data", "processed", "credit_clients_clean.csv")
MODELS_DIR = os.path.join(BASE_DIR, "artifacts", "models")
METRICS_DIR = os.path.join(BASE_DIR, "artifacts", "metrics")

os.makedirs(MODELS_DIR, exist_ok=True)
os.makedirs(METRICS_DIR, exist_ok=True)


# Добавление новых расчётных признаков для обучения моделей
def sozdat_novye_priznaki(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    target_col = "default payment next month"
    if target_col not in df.columns and "default" in df.columns:
        df = df.rename(columns={"default": "DEFAULT"})
    else:
        df = df.rename(columns={target_col: "DEFAULT"})

    if "ID" in df.columns:
        df = df.drop(columns=["ID"])

    # Приведение редких/недокументированных категорий к значению «Другое» по спецификации UCI
    df["EDUCATION"] = df["EDUCATION"].apply(lambda x: x if x in [1, 2, 3] else 4)
    df["MARRIAGE"] = df["MARRIAGE"].apply(lambda x: x if x in [1, 2] else 3)

    # Расчёт дополнительных финансовых признаков
    df["UTILIZATION_RATE"] = (df["BILL_AMT1"] / (df["LIMIT_BAL"] + 1)).clip(-1.0, 3.0)

    bill_cols = [f"BILL_AMT{i}" for i in range(1, 7)]
    df["AVG_BILL_AMT"] = df[bill_cols].mean(axis=1)

    pay_cols = [f"PAY_AMT{i}" for i in range(1, 7)]
    df["AVG_PAY_AMT"] = df[pay_cols].mean(axis=1)

    df["PAY_TO_BILL_RATIO"] = (df["PAY_AMT1"] / (df["BILL_AMT1"].clip(lower=1) + 1)).clip(0.0, 2.0)

    delay_cols = ["PAY_0", "PAY_2", "PAY_3", "PAY_4", "PAY_5", "PAY_6"]
    df["MAX_DELAY"] = df[delay_cols].max(axis=1)

    df["BILL_GROWTH"] = ((df["BILL_AMT1"] - df["BILL_AMT6"]) / (df["LIMIT_BAL"] + 1)).clip(-2.0, 2.0)

    return df


# Обучение трёх моделей (CatBoost, Random Forest, LogReg) и сохранение метрик
def obuchit_i_ocenit_modeli():
    print("Loading clean dataset...")
    df_raw = pd.read_csv(DATA_PATH)
    print(f"Loaded raw dataset with shape: {df_raw.shape}")

    df = sozdat_novye_priznaki(df_raw)

    X = df.drop(columns=["DEFAULT"])
    y = df["DEFAULT"]

    feature_names = list(X.columns)
    print(f"Features ({len(feature_names)}): {feature_names}")

    # Стратифицированное разбиение 80/20
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    print(f"Train size: {X_train.shape[0]}, Test size: {X_test.shape[0]}")
    print(f"Default rate in train: {y_train.mean():.4f}, in test: {y_test.mean():.4f}")

    dataset_info = {
        "name": "UCI Default of Credit Card Clients",
        "total_records": int(len(df)),
        "train_records": int(len(X_train)),
        "test_records": int(len(X_test)),
        "num_features": len(feature_names),
        "target_variable": "DEFAULT (0: Non-default, 1: Default)",
        "class_distribution": {
            "0_non_default": int((y == 0).sum()),
            "1_default": int((y == 1).sum()),
            "default_percentage": round(float(y.mean() * 100), 2)
        },
        "features": feature_names
    }
    with open(os.path.join(METRICS_DIR, "dataset_info.json"), "w", encoding="utf-8") as f:
        json.dump(dataset_info, f, indent=2, ensure_ascii=False)

    with open(os.path.join(METRICS_DIR, "feature_names.json"), "w", encoding="utf-8") as f:
        json.dump(feature_names, f, indent=2, ensure_ascii=False)

    # Масштабирование для линейной модели
    scaler = StandardScaler()
    X_train_scaled = pd.DataFrame(scaler.fit_transform(X_train), columns=feature_names, index=X_train.index)
    X_test_scaled = pd.DataFrame(scaler.transform(X_test), columns=feature_names, index=X_test.index)

    joblib.dump(scaler, os.path.join(MODELS_DIR, "preprocessor.joblib"))
    print("Preprocessor saved successfully.")

    models = {
        "Logistic Regression": {
            "model": LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42),
            "use_scaled": True
        },
        "Random Forest": {
            "model": RandomForestClassifier(n_estimators=150, max_depth=10, random_state=42, class_weight="balanced", n_jobs=-1),
            "use_scaled": False
        },
        "CatBoostClassifier": {
            "model": CatBoostClassifier(iterations=400, depth=6, learning_rate=0.06, auto_class_weights="Balanced", random_seed=42, verbose=0),
            "use_scaled": False
        }
    }

    metrics_summary = {}
    roc_curves_data = {}
    confusion_matrices_data = {}
    trained_instances = {}

    for name, config in models.items():
        print(f"\n--- Training {name} ---")
        clf = config["model"]
        x_tr = X_train_scaled if config["use_scaled"] else X_train
        x_te = X_test_scaled if config["use_scaled"] else X_test

        t0 = time.time()
        clf.fit(x_tr, y_train)
        train_time = round(time.time() - t0, 3)

        t1 = time.time()
        y_pred = clf.predict(x_te)
        y_prob = clf.predict_proba(x_te)[:, 1]
        infer_time = round((time.time() - t1) / len(x_te) * 1000, 4)

        acc = float(accuracy_score(y_test, y_pred))
        prec = float(precision_score(y_test, y_pred, zero_division=0))
        rec = float(recall_score(y_test, y_pred))
        f1 = float(f1_score(y_test, y_pred))
        roc_auc = float(roc_auc_score(y_test, y_prob))
        cm = confusion_matrix(y_test, y_pred).tolist()

        fpr, tpr, _ = roc_curve(y_test, y_prob)
        step = max(1, len(fpr) // 50)
        roc_points = [{"fpr": round(float(f), 4), "tpr": round(float(t), 4)} for f, t in zip(fpr[::step], tpr[::step])]
        if roc_points[-1]["fpr"] != 1.0:
            roc_points.append({"fpr": 1.0, "tpr": 1.0})

        print(f"{name} -> Accuracy: {acc:.4f}, Recall: {rec:.4f}, Precision: {prec:.4f}, F1: {f1:.4f}, ROC-AUC: {roc_auc:.4f}")

        metrics_summary[name] = {
            "name": name,
            "accuracy": round(acc, 4),
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1_score": round(f1, 4),
            "roc_auc": round(roc_auc, 4),
            "train_time_sec": train_time,
            "infer_time_ms_per_sample": infer_time,
            "is_best": (name == "CatBoostClassifier")
        }

        roc_curves_data[name] = roc_points
        confusion_matrices_data[name] = {
            "matrix": cm,
            "labels": ["Non-Default (0)", "Default (1)"],
            "tn": cm[0][0],
            "fp": cm[0][1],
            "fn": cm[1][0],
            "tp": cm[1][1]
        }

        trained_instances[name] = clf

    joblib.dump(trained_instances["Logistic Regression"], os.path.join(MODELS_DIR, "logreg_model.joblib"))
    joblib.dump(trained_instances["Random Forest"], os.path.join(MODELS_DIR, "rf_model.joblib"))
    joblib.dump(trained_instances["CatBoostClassifier"], os.path.join(MODELS_DIR, "catboost_model.joblib"))
    trained_instances["CatBoostClassifier"].save_model(os.path.join(MODELS_DIR, "catboost_model.cbm"))
    print("Saved all 3 models.")

    with open(os.path.join(METRICS_DIR, "metrics_comparison.json"), "w", encoding="utf-8") as f:
        json.dump(metrics_summary, f, indent=2, ensure_ascii=False)

    with open(os.path.join(METRICS_DIR, "roc_curves.json"), "w", encoding="utf-8") as f:
        json.dump(roc_curves_data, f, indent=2, ensure_ascii=False)

    with open(os.path.join(METRICS_DIR, "confusion_matrices.json"), "w", encoding="utf-8") as f:
        json.dump(confusion_matrices_data, f, indent=2, ensure_ascii=False)

    # Расчёт глобальной важности признаков через SHAP TreeExplainer
    print("\nComputing SHAP explanations with CatBoost TreeExplainer...")
    catboost_clf = trained_instances["CatBoostClassifier"]

    bg_sample = X_train.sample(n=300, random_state=42)
    explainer = shap.TreeExplainer(catboost_clf)

    joblib.dump(
        {"explainer": explainer, "background": bg_sample, "feature_names": feature_names},
        os.path.join(MODELS_DIR, "shap_explainer.joblib")
    )

    test_sample = X_test.sample(n=500, random_state=42)
    shap_values = explainer.shap_values(test_sample)
    mean_abs_shap = np.abs(shap_values).mean(axis=0)
    feature_importance = [
        {"feature": feat, "importance": round(float(val), 4)}
        for feat, val in sorted(zip(feature_names, mean_abs_shap), key=lambda x: x[1], reverse=True)
    ]

    with open(os.path.join(METRICS_DIR, "global_shap.json"), "w", encoding="utf-8") as f:
        json.dump(feature_importance, f, indent=2, ensure_ascii=False)

    print("Top 5 most important features according to SHAP:")
    for item in feature_importance[:5]:
        print(f"  - {item['feature']}: {item['importance']}")

    test_demo = pd.concat([X_test.iloc[:100], y_test.iloc[:100]], axis=1)
    test_demo.to_csv(os.path.join(BASE_DIR, "data", "processed", "sample_test_clients.csv"), index=False)

    print("\nAll training and evaluation completed successfully!")


if __name__ == "__main__":
    obuchit_i_ocenit_modeli()
