"""
Model Evaluation, Comparison & Explainability Endpoints.
"""

from fastapi import APIRouter
from backend.app.services.ml_service import load_metrics_summary

router = APIRouter(prefix="/api/models", tags=["Model Evaluation & Explainability"])


@router.get("/benchmarks")
def get_benchmarks():
    """Returns genuine evaluation metrics (MAE, RMSE, R2, Accuracy, F1) for all trained models."""
    summary = load_metrics_summary()
    return {
        "metadata": summary.get("metadata", {}),
        "regression_benchmarks": summary.get("regression_benchmarks", {}),
        "classification_benchmarks": summary.get("classification_benchmarks", {}),
    }


@router.get("/feature-importance")
def get_feature_importance():
    """Returns feature importances for Random Forest and XGBoost."""
    summary = load_metrics_summary()
    return {
        "random_forest": summary.get("feature_importance_rf", []),
        "xgboost": summary.get("feature_importance_xgb", []),
    }


@router.get("/pred-vs-actual")
def get_pred_vs_actual(limit: int = 100):
    """Returns chronological test-set sample showing actual vs predicted volume curves."""
    summary = load_metrics_summary()
    samples = summary.get("pred_vs_actual_samples", [])
    return samples[:limit]
