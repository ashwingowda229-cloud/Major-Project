"""
Machine Learning-Based Traffic Flow Optimization in Smart Cities
Modules 3, 4, 5: Model Training, Evaluation & Benchmarking Pipeline
Trains Linear Regression, Random Forest, and XGBoost for:
1. Continuous Traffic Volume Prediction (Regression)
2. Congestion Level Classification (3 Categories: Low, Medium, High)
Saves model binaries (.joblib) and authentic evaluation metrics (JSON).
"""

import os
import json
import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from xgboost import XGBRegressor, XGBClassifier
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score,
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
)


def run_training_pipeline(
    features_csv: str = "ml/datasets/processed/metro_traffic_features.csv",
    models_dir: str = "ml/saved_models",
):
    print("=" * 70)
    print("STAGE 4 & 5: TRAINING ML MODELS FOR TRAFFIC PREDICTION & CLASSIFICATION")
    print("=" * 70)

    os.makedirs(models_dir, exist_ok=True)
    df = pd.read_csv(features_csv)
    df["date_time"] = pd.to_datetime(df["date_time"])
    df = df.sort_values("date_time").reset_index(drop=True)

    feature_cols = [
        "hour", "day_of_week", "month", "is_weekend", "is_peak_hour", "is_holiday",
        "hour_sin", "hour_cos", "day_sin", "day_cos", "month_sin", "month_cos",
        "traffic_lag_1", "traffic_lag_2", "traffic_lag_24",
        "rolling_mean_3h", "rolling_mean_6h", "rolling_mean_24h",
        "temp_celsius", "rain_1h", "snow_1h", "clouds_all"
    ]

    target_reg = "traffic_volume"

    # Chronological 80/20 train/test split to prevent temporal leakage
    split_idx = int(len(df) * 0.8)
    train_df = df.iloc[:split_idx].copy()
    test_df = df.iloc[split_idx:].copy()

    X_train = train_df[feature_cols]
    y_train_reg = train_df[target_reg]
    X_test = test_df[feature_cols]
    y_test_reg = test_df[target_reg]

    print(f"Total records: {len(df)}")
    print(f"Training split: {len(train_df)} rows ({train_df['date_time'].min()} to {train_df['date_time'].max()})")
    print(f"Testing split:  {len(test_df)} rows ({test_df['date_time'].min()} to {test_df['date_time'].max()})")

    # =========================================================================
    # PART 1: REGRESSION MODELS (Traffic Volume Prediction)
    # =========================================================================
    print("\n--- Training Regression Models ---")

    # 1. Linear Regression (Baseline)
    print("1/3 Training Linear Regression...")
    lr_model = LinearRegression()
    lr_model.fit(X_train, y_train_reg)
    y_pred_lr = lr_model.predict(X_test)

    # 2. Random Forest Regressor
    print("2/3 Training Random Forest Regressor...")
    rf_reg = RandomForestRegressor(
        n_estimators=100,
        max_depth=16,
        min_samples_split=5,
        random_state=42,
        n_jobs=-1
    )
    rf_reg.fit(X_train, y_train_reg)
    y_pred_rf = rf_reg.predict(X_test)

    # 3. XGBoost Regressor
    print("3/3 Training XGBoost Regressor...")
    xgb_reg = XGBRegressor(
        n_estimators=150,
        max_depth=6,
        learning_rate=0.08,
        subsample=0.85,
        colsample_bytree=0.85,
        random_state=42,
        n_jobs=-1
    )
    xgb_reg.fit(X_train, y_train_reg)
    y_pred_xgb = xgb_reg.predict(X_test)

    def calc_reg_metrics(y_true, y_pred):
        mae = float(mean_absolute_error(y_true, y_pred))
        rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
        r2 = float(r2_score(y_true, y_pred))
        return {"mae": round(mae, 2), "rmse": round(rmse, 2), "r2": round(r2, 4)}

    reg_metrics = {
        "Linear Regression": calc_reg_metrics(y_test_reg, y_pred_lr),
        "Random Forest Regressor": calc_reg_metrics(y_test_reg, y_pred_rf),
        "XGBoost Regressor": calc_reg_metrics(y_test_reg, y_pred_xgb),
    }

    print("\nRegression Benchmark Results on 20% Held-out Test Set:")
    for model_name, m in reg_metrics.items():
        print(f"  {model_name:<25}: MAE={m['mae']:<8} RMSE={m['rmse']:<8} R²={m['r2']}")

    # =========================================================================
    # PART 2: CONGESTION CLASSIFICATION (3 Categories: Low, Medium, High)
    # =========================================================================
    print("\n--- Training Congestion Classification Models ---")
    # Derived strictly from training set tertiles (avoiding lookahead leakage)
    q1 = float(train_df[target_reg].quantile(0.333))
    q2 = float(train_df[target_reg].quantile(0.667))
    print(f"Documented Training Thresholds for Congestion Tiers:")
    print(f"  Low Traffic:    Volume < {q1:.1f}")
    print(f"  Medium Traffic: {q1:.1f} <= Volume < {q2:.1f}")
    print(f"  High Traffic:   Volume >= {q2:.1f}")

    def label_congestion(vol):
        if vol < q1:
            return 0  # Low Traffic
        elif vol < q2:
            return 1  # Medium Traffic
        else:
            return 2  # High Traffic

    y_train_clf = train_df[target_reg].apply(label_congestion)
    y_test_clf = test_df[target_reg].apply(label_congestion)

    # 1. Random Forest Classifier
    print("1/2 Training Random Forest Classifier...")
    rf_clf = RandomForestClassifier(
        n_estimators=100,
        max_depth=14,
        random_state=42,
        n_jobs=-1
    )
    rf_clf.fit(X_train, y_train_clf)
    y_pred_rf_clf = rf_clf.predict(X_test)

    # 2. XGBoost Classifier
    print("2/2 Training XGBoost Classifier...")
    xgb_clf = XGBClassifier(
        n_estimators=150,
        max_depth=5,
        learning_rate=0.08,
        random_state=42,
        n_jobs=-1
    )
    xgb_clf.fit(X_train, y_train_clf)
    y_pred_xgb_clf = xgb_clf.predict(X_test)

    categories = ["Low Traffic", "Medium Traffic", "High Traffic"]

    def calc_clf_metrics(y_true, y_pred):
        acc = float(accuracy_score(y_true, y_pred))
        prec = float(precision_score(y_true, y_pred, average="weighted", zero_division=0))
        rec = float(recall_score(y_true, y_pred, average="weighted", zero_division=0))
        f1 = float(f1_score(y_true, y_pred, average="weighted", zero_division=0))
        cm = confusion_matrix(y_true, y_pred).tolist()
        return {
            "accuracy": round(acc, 4),
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1_score": round(f1, 4),
            "confusion_matrix": cm,
            "classes": categories,
        }

    clf_metrics = {
        "Random Forest Classifier": calc_clf_metrics(y_test_clf, y_pred_rf_clf),
        "XGBoost Classifier": calc_clf_metrics(y_test_clf, y_pred_xgb_clf),
    }

    print("\nClassification Benchmark Results:")
    for model_name, m in clf_metrics.items():
        print(f"  {model_name:<25}: Accuracy={m['accuracy']*100:.2f}% F1={m['f1_score']:.4f}")

    # =========================================================================
    # PART 3: FEATURE IMPORTANCE & SERIALIZATION
    # =========================================================================
    # Extract feature importances
    rf_importances = [
        {"feature": feat, "importance": round(float(imp), 4)}
        for feat, imp in zip(feature_cols, rf_reg.feature_importances_)
    ]
    rf_importances = sorted(rf_importances, key=lambda x: x["importance"], reverse=True)

    xgb_importances = [
        {"feature": feat, "importance": round(float(imp), 4)}
        for feat, imp in zip(feature_cols, xgb_reg.feature_importances_)
    ]
    xgb_importances = sorted(xgb_importances, key=lambda x: x["importance"], reverse=True)

    # Prepare prediction vs actual sample (120 consecutive hourly points from test set)
    sample_size = 120
    test_sample = test_df.iloc[:sample_size].copy()
    pred_vs_actual_samples = []
    for i in range(sample_size):
        pred_vs_actual_samples.append({
            "timestamp": test_sample.iloc[i]["date_time"].strftime("%Y-%m-%d %H:%M"),
            "actual": int(y_test_reg.iloc[i]),
            "predicted_linear": round(float(y_pred_lr[i]), 1),
            "predicted_rf": round(float(y_pred_rf[i]), 1),
            "predicted_xgb": round(float(y_pred_xgb[i]), 1),
            "hour": int(test_sample.iloc[i]["hour"]),
        })

    # Save models
    print("\nSaving trained model binaries (.joblib)...")
    joblib.dump(lr_model, os.path.join(models_dir, "traffic_regressor_lr.joblib"))
    joblib.dump(rf_reg, os.path.join(models_dir, "traffic_regressor_rf.joblib"))
    joblib.dump(xgb_reg, os.path.join(models_dir, "traffic_regressor_xgb.joblib"))
    joblib.dump(rf_clf, os.path.join(models_dir, "traffic_classifier_rf.joblib"))
    joblib.dump(xgb_clf, os.path.join(models_dir, "traffic_classifier_xgb.joblib"))

    # Save summary metadata
    summary = {
        "metadata": {
            "dataset": "UCI Metro Interstate Traffic Volume",
            "total_records": len(df),
            "train_records": len(train_df),
            "test_records": len(test_df),
            "feature_columns": feature_cols,
            "target": target_reg,
            "congestion_thresholds": {"low_medium_q1": round(q1, 1), "medium_high_q2": round(q2, 1)},
            "categories": categories,
        },
        "regression_benchmarks": reg_metrics,
        "classification_benchmarks": clf_metrics,
        "feature_importance_rf": rf_importances,
        "feature_importance_xgb": xgb_importances,
        "pred_vs_actual_samples": pred_vs_actual_samples,
    }

    summary_file = os.path.join(models_dir, "metrics_summary.json")
    with open(summary_file, "w") as f:
        json.dump(summary, f, indent=2)

    print(f"Saved complete metrics summary to: {summary_file}")
    print("=" * 70)
    print("MODEL TRAINING COMPLETE!")
    print("=" * 70)
    return summary


if __name__ == "__main__":
    run_training_pipeline()
