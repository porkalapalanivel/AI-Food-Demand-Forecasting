"""
Model training and evaluation script for Food Demand Forecasting.
Trains multiple Scikit-learn regression pipelines on preprocessed MySQL food_records,
evaluates them using hold-out split and 5-fold cross-validation, selects the
best model, refits on the full dataset, and persists the model & metadata.
"""

import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple
import joblib
import numpy as np
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_absolute_percentage_error, r2_score, root_mean_squared_error
from sklearn.model_selection import KFold, cross_validate, train_test_split
from sklearn.pipeline import Pipeline

from config import Config
from ml.data_preprocessing import (
    FEATURE_COLUMNS,
    TARGET_COLUMN,
    build_preprocessor,
    extract_item_catalog,
    prepare_training_data,
)

MODEL_FILENAME = "demand_model.joblib"
METADATA_FILENAME = "model_metadata.json"


def _get_candidate_models() -> Dict[str, Any]:
    """Return candidate Scikit-learn regressors to benchmark."""
    return {
        "RidgeRegression": Ridge(alpha=1.0),
        "RandomForestRegressor": RandomForestRegressor(
            n_estimators=200,
            max_depth=8,
            min_samples_leaf=1,
            random_state=42,
        ),
        "GradientBoostingRegressor": GradientBoostingRegressor(
            n_estimators=150,
            learning_rate=0.05,
            max_depth=3,
            random_state=42,
        ),
    }


def _evaluate_pipeline(
    name: str,
    estimator: Any,
    X,
    y,
    X_train,
    X_test,
    y_train,
    y_test,
) -> Tuple[Dict[str, Any], Pipeline]:
    """Benchmark a candidate estimator using hold-out split and K-Fold CV."""
    pipeline = Pipeline(
        steps=[
            ("preprocessor", build_preprocessor()),
            ("regressor", estimator),
        ]
    )

    # 1. Hold-out split evaluation
    pipeline.fit(X_train, y_train)
    y_pred_test = pipeline.predict(X_test)

    test_mae = float(mean_absolute_error(y_test, y_pred_test))
    test_rmse = float(root_mean_squared_error(y_test, y_pred_test))
    test_r2 = float(r2_score(y_test, y_pred_test))
    test_mape = float(mean_absolute_percentage_error(y_test, y_pred_test) * 100.0)

    # 2. K-Fold cross-validation across the full dataset
    n_splits = min(5, len(X))
    cv = KFold(n_splits=n_splits, shuffle=True, random_state=42)
    cv_pipeline = Pipeline(
        steps=[
            ("preprocessor", build_preprocessor()),
            ("regressor", estimator),
        ]
    )
    cv_results = cross_validate(
        cv_pipeline,
        X,
        y,
        cv=cv,
        scoring={
            "mae": "neg_mean_absolute_error",
            "rmse": "neg_root_mean_squared_error",
            "r2": "r2",
        },
        return_train_score=False,
    )

    cv_mae = float(-np.mean(cv_results["test_mae"]))
    cv_rmse = float(-np.mean(cv_results["test_rmse"]))
    cv_r2 = float(np.mean(cv_results["test_r2"]))

    metrics = {
        "model_name": name,
        "test_mae": round(test_mae, 3),
        "test_rmse": round(test_rmse, 3),
        "test_r2": round(test_r2, 4),
        "test_mape_pct": round(test_mape, 2),
        "cv_folds": n_splits,
        "cv_mae": round(cv_mae, 3),
        "cv_rmse": round(cv_rmse, 3),
        "cv_r2": round(cv_r2, 4),
    }
    return metrics, pipeline


def train_and_save_model(save_processed: bool = True) -> Dict[str, Any]:
    """
    Execute the complete training workflow:
    1. Load & preprocess MySQL food_records.
    2. Evaluate Ridge, RandomForest, and GradientBoosting models.
    3. Select the model with the lowest cross-validated RMSE.
    4. Refit the winning pipeline on all available records and save artifacts.
    """
    X, y, featured_df = prepare_training_data(save_processed=save_processed)

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=42,
    )

    candidates = _get_candidate_models()
    comparison: List[Dict[str, Any]] = []

    for model_name, estimator in candidates.items():
        metrics, _ = _evaluate_pipeline(
            model_name,
            estimator,
            X,
            y,
            X_train,
            X_test,
            y_train,
            y_test,
        )
        comparison.append(metrics)

    # Sort models by lowest CV RMSE (most reliable metric on small/medium datasets)
    comparison.sort(key=lambda m: m["cv_rmse"])
    best_metrics = comparison[0]
    best_model_name = best_metrics["model_name"]

    # Refit winning pipeline on 100% of historical data for production inference
    best_estimator = _get_candidate_models()[best_model_name]
    final_pipeline = Pipeline(
        steps=[
            ("preprocessor", build_preprocessor()),
            ("regressor", best_estimator),
        ]
    )
    final_pipeline.fit(X, y)

    # Persist artifacts
    Config.MODEL_DIR.mkdir(parents=True, exist_ok=True)
    model_path = Config.MODEL_DIR / MODEL_FILENAME
    metadata_path = Config.MODEL_DIR / METADATA_FILENAME

    joblib.dump(final_pipeline, model_path)

    catalog = extract_item_catalog(featured_df)
    metadata = {
        "best_model": best_model_name,
        "target_column": TARGET_COLUMN,
        "feature_columns": FEATURE_COLUMNS,
        "record_count": int(len(featured_df)),
        "train_split_count": int(len(X_train)),
        "test_split_count": int(len(X_test)),
        "metrics": best_metrics,
        "model_comparison": comparison,
        "catalog": catalog,
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "model_path": str(model_path),
    }

    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    return metadata


if __name__ == "__main__":
    summary = train_and_save_model(save_processed=True)
    print("=" * 72)
    print("FOOD DEMAND FORECASTING - MODEL TRAINING & EVALUATION SUMMARY")
    print("=" * 72)
    print(f"Dataset Records : {summary['record_count']} (Train: {summary['train_split_count']}, Test: {summary['test_split_count']})")
    print(f"Winning Model   : {summary['best_model']}")
    print(f"Saved Artifact  : {summary['model_path']}")
    print("-" * 72)
    print(f"{'Model':<26} {'Test MAE':>9} {'Test RMSE':>10} {'Test R2':>9} {'CV MAE':>8} {'CV RMSE':>9} {'CV R2':>8}")
    print("-" * 72)
    for row in summary["model_comparison"]:
        print(
            f"{row['model_name']:<26} "
            f"{row['test_mae']:>9.3f} "
            f"{row['test_rmse']:>10.3f} "
            f"{row['test_r2']:>9.4f} "
            f"{row['cv_mae']:>8.3f} "
            f"{row['cv_rmse']:>9.3f} "
            f"{row['cv_r2']:>8.4f}"
        )
    print("=" * 72)
