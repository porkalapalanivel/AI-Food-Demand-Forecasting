"""
Inference and Waste Optimization module for Food Demand Forecasting.
Loads the trained Scikit-learn pipeline and item catalog metadata to generate
demand forecasts, optimal preparation quantities, and waste-reduction metrics.
"""

import json
from datetime import timedelta
from typing import Any, Dict, List, Optional, Tuple
import joblib
import pandas as pd

from config import Config
from ml.data_preprocessing import build_inference_dataframe
from ml.train_model import METADATA_FILENAME, MODEL_FILENAME, train_and_save_model

_cached_model: Optional[Any] = None
_cached_metadata: Optional[Dict[str, Any]] = None


def load_model_artifacts(force_reload: bool = False) -> Tuple[Any, Dict[str, Any]]:
    """
    Load the trained Scikit-learn Pipeline and model metadata from disk.
    Trains automatically if artifacts are missing.
    """
    global _cached_model, _cached_metadata

    model_path = Config.MODEL_DIR / MODEL_FILENAME
    metadata_path = Config.MODEL_DIR / METADATA_FILENAME

    if not model_path.exists() or not metadata_path.exists():
        train_and_save_model(save_processed=True)
        force_reload = True

    if force_reload or _cached_model is None or _cached_metadata is None:
        _cached_model = joblib.load(model_path)
        with open(metadata_path, "r", encoding="utf-8") as f:
            _cached_metadata = json.load(f)

    return _cached_model, _cached_metadata


def _calculate_waste_optimization(
    predicted_demand: int,
    payload: Dict[str, Any],
    metadata: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Calculate waste-optimized preparation quantity, expected waste reduction,
    and cost savings relative to historical baseline overproduction.
    """
    catalog = metadata.get("catalog", {})
    food_name = str(payload.get("food_name", "")).strip()
    category = str(payload.get("category", "")).strip()

    item_info = catalog.get("items", {}).get(food_name, {})
    cat_info = catalog.get("categories", {}).get(category, {})
    global_info = catalog.get("global", {})

    unit_cost = float(
        payload.get("unit_cost")
        or item_info.get("unit_cost")
        or cat_info.get("unit_cost")
        or global_info.get("unit_cost", 1.50)
    )
    avg_waste_rate = float(
        item_info.get(
            "avg_waste_rate",
            cat_info.get("avg_waste_rate", global_info.get("avg_waste_rate", 0.12)),
        )
    )
    avg_prepared = float(
        item_info.get(
            "avg_prepared",
            cat_info.get("avg_prepared", predicted_demand * (1.0 + avg_waste_rate)),
        )
    )

    is_promo = int(payload.get("promotion_active", 0))
    is_holiday = int(payload.get("is_holiday", 0))

    # Dynamic safety buffer: tighter when historical waste rate is high
    if avg_waste_rate >= 0.15:
        safety_buffer = 0.03
    elif is_promo or is_holiday:
        safety_buffer = 0.07
    else:
        safety_buffer = 0.05

    recommended_prep_qty = max(predicted_demand, int(round(predicted_demand * (1.0 + safety_buffer))))

    # Historical baseline waste vs optimized residual buffer waste
    baseline_expected_waste = max(1.0, avg_prepared - predicted_demand)
    if avg_prepared <= predicted_demand:
        baseline_expected_waste = max(1.0, predicted_demand * avg_waste_rate)

    optimized_expected_waste = max(0.0, recommended_prep_qty - predicted_demand)
    units_saved = max(0.0, baseline_expected_waste - optimized_expected_waste)

    expected_waste_reduction_pct = min(
        95.0,
        round((units_saved / max(baseline_expected_waste, 1.0)) * 100.0, 2),
    )
    estimated_cost_savings = round(units_saved * unit_cost, 2)

    # Confidence score based on model CV R2 and whether item was in training catalog
    cv_r2 = float(metadata.get("metrics", {}).get("cv_r2", 0.75))
    base_confidence = max(55.0, min(97.0, 65.0 + cv_r2 * 30.0))
    if not item_info:
        base_confidence = max(50.0, base_confidence - 10.0)
    confidence_score = round(base_confidence, 2)

    if avg_waste_rate >= 0.15:
        guidance = (
            f"High historical waste ({avg_waste_rate * 100:.1f}%). "
            f"Tighten prep to {recommended_prep_qty} units using a {safety_buffer * 100:.0f}% buffer."
        )
    elif is_promo or is_holiday:
        guidance = (
            f"Peak/promo demand expected. Prepare {recommended_prep_qty} units "
            f"(+{safety_buffer * 100:.0f}% buffer) to prevent stockouts."
        )
    else:
        guidance = (
            f"Prepare {recommended_prep_qty} units ({safety_buffer * 100:.0f}% buffer above "
            f"predicted demand of {predicted_demand}) for optimal waste control."
        )

    return {
        "recommended_prep_qty": recommended_prep_qty,
        "safety_buffer_pct": round(safety_buffer * 100.0, 1),
        "historical_avg_waste_pct": round(avg_waste_rate * 100.0, 2),
        "expected_waste_reduction_pct": expected_waste_reduction_pct,
        "estimated_units_saved": round(units_saved, 1),
        "estimated_cost_savings": estimated_cost_savings,
        "confidence_score": confidence_score,
        "optimization_guidance": guidance,
    }


def predict_demand(payload: Dict[str, Any], force_reload: bool = False) -> Dict[str, Any]:
    """
    Predict food demand for a given item and context, returning both the
    forecasted demand and waste-optimized preparation recommendation.
    """
    model, metadata = load_model_artifacts(force_reload=force_reload)
    catalog = metadata.get("catalog", {})

    X_input = build_inference_dataframe(payload, catalog=catalog)
    raw_prediction = float(model.predict(X_input)[0])
    predicted_demand = max(1, int(round(raw_prediction)))

    optimization = _calculate_waste_optimization(predicted_demand, payload, metadata)
    pred_date = pd.to_datetime(payload.get("prediction_date") or pd.Timestamp.today().date())

    return {
        "food_name": str(X_input["food_name"].iloc[0]),
        "category": str(X_input["category"].iloc[0]),
        "meal_type": str(X_input["meal_type"].iloc[0]),
        "prediction_date": pred_date.strftime("%Y-%m-%d"),
        "day_of_week": pred_date.day_name(),
        "is_weekend": int(X_input["is_weekend"].iloc[0]),
        "is_holiday": int(X_input["is_holiday"].iloc[0]),
        "promotion_active": int(X_input["promotion_active"].iloc[0]),
        "weather_condition": str(X_input["weather_condition"].iloc[0]),
        "predicted_demand": predicted_demand,
        "raw_prediction": round(raw_prediction, 2),
        "model_used": metadata.get("best_model", "Unknown"),
        **optimization,
    }


def predict_multi_day(payload: Dict[str, Any], days: int = 7) -> List[Dict[str, Any]]:
    """Generate a multi-day sequential demand forecast starting from prediction_date."""
    start_date = pd.to_datetime(payload.get("prediction_date") or pd.Timestamp.today().date())
    forecasts: List[Dict[str, Any]] = []

    for offset in range(days):
        target_date = start_date + timedelta(days=offset)
        day_payload = dict(payload)
        day_payload["prediction_date"] = target_date.strftime("%Y-%m-%d")
        day_payload["is_weekend"] = 1 if target_date.day_of_week >= 5 else 0
        forecasts.append(predict_demand(day_payload))

    return forecasts


if __name__ == "__main__":
    samples = [
        {
            "food_name": "Vegetable Biryani",
            "category": "Main Course",
            "meal_type": "Lunch",
            "prediction_date": "2026-12-19",
            "is_holiday": 0,
            "promotion_active": 1,
            "weather_condition": "Sunny",
        },
        {
            "food_name": "Garden Caesar Salad",
            "category": "Produce",
            "meal_type": "Dinner",
            "prediction_date": "2026-12-21",
            "is_holiday": 0,
            "promotion_active": 0,
            "weather_condition": "Rainy",
        },
        {
            "food_name": "Whole Wheat Croissant",
            "category": "Bakery",
            "meal_type": "Breakfast",
            "prediction_date": "2026-12-20",
            "is_holiday": 0,
            "promotion_active": 1,
            "weather_condition": "Sunny",
        },
    ]

    print("=" * 72)
    print("FOOD DEMAND FORECASTING - SAMPLE INFERENCE RESULTS")
    print("=" * 72)
    for sample in samples:
        res = predict_demand(sample)
        print(
            f"{res['food_name']} ({res['prediction_date']}, {res['day_of_week']}, {res['weather_condition']}, Promo={res['promotion_active']}):\n"
            f"  Predicted Demand     : {res['predicted_demand']} units (Model: {res['model_used']})\n"
            f"  Recommended Prep Qty : {res['recommended_prep_qty']} units (Buffer: +{res['safety_buffer_pct']}%)\n"
            f"  Expected Waste Red.  : {res['expected_waste_reduction_pct']}% (Est. Savings: ${res['estimated_cost_savings']})\n"
            f"  Confidence Score     : {res['confidence_score']}%\n"
            f"  Guidance             : {res['optimization_guidance']}\n"
        )
