"""
Data preprocessing and feature engineering module for Food Demand Forecasting.
Fetches historical food records from MySQL, cleans and validates fields with
Pandas and NumPy, engineers temporal/economic features without target leakage,
and builds the Scikit-learn ColumnTransformer preprocessing pipeline.
"""

from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from config import Config
from database.db import execute_query

CATEGORICAL_FEATURES: List[str] = [
    "food_name",
    "category",
    "meal_type",
    "weather_condition",
]

NUMERIC_FEATURES: List[str] = [
    "is_weekend",
    "is_holiday",
    "promotion_active",
    "unit_cost",
    "selling_price",
    "profit_margin",
    "month",
    "day_of_month",
    "day_of_week_num",
    "day_sin",
    "day_cos",
]

FEATURE_COLUMNS: List[str] = CATEGORICAL_FEATURES + NUMERIC_FEATURES
TARGET_COLUMN: str = "quantity_sold"


def load_food_records_from_db() -> pd.DataFrame:
    """Load historical food records from MySQL into a Pandas DataFrame."""
    query = """
        SELECT
            id,
            record_date,
            food_name,
            category,
            meal_type,
            day_of_week,
            is_weekend,
            is_holiday,
            promotion_active,
            weather_condition,
            unit_cost,
            selling_price,
            quantity_prepared,
            quantity_sold,
            quantity_wasted,
            waste_reason
        FROM food_records
        ORDER BY record_date ASC, id ASC
    """
    rows = execute_query(query, fetch_all=True)
    if not rows:
        raise ValueError("No records found in the 'food_records' table.")
    return pd.DataFrame(rows)


def clean_food_data(df: pd.DataFrame) -> pd.DataFrame:
    """Clean types, handle missing values, and validate quantities."""
    cleaned = df.copy()

    # Parse date column
    cleaned["record_date"] = pd.to_datetime(cleaned["record_date"], errors="coerce")
    cleaned = cleaned.dropna(subset=["record_date", "food_name"]).reset_index(drop=True)

    # Convert decimal/numeric columns cleanly
    numeric_cols = [
        "is_weekend",
        "is_holiday",
        "promotion_active",
        "unit_cost",
        "selling_price",
        "quantity_prepared",
        "quantity_sold",
        "quantity_wasted",
    ]
    for col in numeric_cols:
        if col in cleaned.columns:
            cleaned[col] = pd.to_numeric(cleaned[col], errors="coerce")

    # Fill missing numeric values safely
    for flag_col in ("is_weekend", "is_holiday", "promotion_active"):
        if flag_col in cleaned.columns:
            cleaned[flag_col] = cleaned[flag_col].fillna(0).astype(int)

    for price_col in ("unit_cost", "selling_price"):
        if price_col in cleaned.columns:
            median_val = cleaned[price_col].median()
            cleaned[price_col] = cleaned[price_col].fillna(0.0 if pd.isna(median_val) else median_val).astype(float)

    # Drop invalid target/quantity rows
    cleaned = cleaned.dropna(subset=["quantity_sold", "quantity_prepared"])
    cleaned = cleaned[
        (cleaned["quantity_sold"] >= 0)
        & (cleaned["quantity_prepared"] >= 0)
        & (cleaned["quantity_wasted"].fillna(0) >= 0)
    ].reset_index(drop=True)

    # Clean categorical text columns
    for cat_col in CATEGORICAL_FEATURES:
        if cat_col in cleaned.columns:
            cleaned[cat_col] = cleaned[cat_col].fillna("Unknown").astype(str).str.strip()

    cleaned["day_of_week"] = cleaned["record_date"].dt.day_name()
    return cleaned


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Create temporal, cyclical, and economic features without target leakage."""
    featured = df.copy()

    featured["month"] = featured["record_date"].dt.month.astype(int)
    featured["day_of_month"] = featured["record_date"].dt.day.astype(int)
    featured["day_of_week_num"] = featured["record_date"].dt.day_of_week.astype(int)

    # Ensure weekend flag matches date when needed
    featured["is_weekend"] = np.where(
        featured["is_weekend"].isin([0, 1]),
        featured["is_weekend"],
        (featured["day_of_week_num"] >= 5).astype(int),
    ).astype(int)

    # Cyclical encoding for day-of-week periodicity
    featured["day_sin"] = np.sin(2 * np.pi * featured["day_of_week_num"] / 7.0)
    featured["day_cos"] = np.cos(2 * np.pi * featured["day_of_week_num"] / 7.0)

    # Unit margin feature
    featured["profit_margin"] = (featured["selling_price"] - featured["unit_cost"]).astype(float)

    # Analytics columns for processed dataset export (not used as prediction inputs)
    if "quantity_prepared" in featured.columns and "quantity_wasted" in featured.columns:
        featured["waste_rate"] = np.where(
            featured["quantity_prepared"] > 0,
            featured["quantity_wasted"] / featured["quantity_prepared"],
            0.0,
        )

    return featured


def build_preprocessor() -> ColumnTransformer:
    """Create the Scikit-learn preprocessing pipeline for categorical and numeric features."""
    categorical_transformer = OneHotEncoder(handle_unknown="ignore", sparse_output=False)
    numeric_transformer = StandardScaler()

    return ColumnTransformer(
        transformers=[
            ("cat", categorical_transformer, CATEGORICAL_FEATURES),
            ("num", numeric_transformer, NUMERIC_FEATURES),
        ],
        remainder="drop",
    )


def extract_item_catalog(df: pd.DataFrame) -> Dict[str, Any]:
    """Compute item-level and category-level reference statistics for inference & waste optimization."""
    item_stats: Dict[str, Dict[str, Any]] = {}
    for food_name, grp in df.groupby("food_name"):
        item_stats[str(food_name)] = {
            "category": str(grp["category"].mode().iloc[0]),
            "meal_type": str(grp["meal_type"].mode().iloc[0]),
            "unit_cost": round(float(grp["unit_cost"].mean()), 2),
            "selling_price": round(float(grp["selling_price"].mean()), 2),
            "avg_prepared": round(float(grp["quantity_prepared"].mean()), 2),
            "avg_sold": round(float(grp["quantity_sold"].mean()), 2),
            "std_sold": round(float(grp["quantity_sold"].std(ddof=0)), 2),
            "avg_wasted": round(float(grp["quantity_wasted"].mean()), 2),
            "avg_waste_rate": round(
                float(grp["quantity_wasted"].sum() / max(grp["quantity_prepared"].sum(), 1)),
                4,
            ),
            "record_count": int(len(grp)),
        }

    category_stats: Dict[str, Dict[str, float]] = {}
    for category, grp in df.groupby("category"):
        category_stats[str(category)] = {
            "unit_cost": round(float(grp["unit_cost"].mean()), 2),
            "selling_price": round(float(grp["selling_price"].mean()), 2),
            "avg_sold": round(float(grp["quantity_sold"].mean()), 2),
            "avg_prepared": round(float(grp["quantity_prepared"].mean()), 2),
            "avg_waste_rate": round(
                float(grp["quantity_wasted"].sum() / max(grp["quantity_prepared"].sum(), 1)),
                4,
            ),
        }

    global_stats = {
        "unit_cost": round(float(df["unit_cost"].mean()), 2),
        "selling_price": round(float(df["selling_price"].mean()), 2),
        "avg_sold": round(float(df["quantity_sold"].mean()), 2),
        "avg_prepared": round(float(df["quantity_prepared"].mean()), 2),
        "avg_waste_rate": round(
            float(df["quantity_wasted"].sum() / max(df["quantity_prepared"].sum(), 1)),
            4,
        ),
    }

    return {
        "items": item_stats,
        "categories": category_stats,
        "global": global_stats,
    }


def prepare_training_data(save_processed: bool = True) -> Tuple[pd.DataFrame, pd.Series, pd.DataFrame]:
    """Load, clean, engineer features, and optionally save processed CSV for traceability."""
    raw_df = load_food_records_from_db()
    cleaned_df = clean_food_data(raw_df)
    featured_df = engineer_features(cleaned_df)

    if save_processed:
        Config.DATA_PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
        processed_path = Config.DATA_PROCESSED_DIR / "cleaned_food_records.csv"
        featured_df.to_csv(processed_path, index=False)

    X = featured_df[FEATURE_COLUMNS].copy()
    y = featured_df[TARGET_COLUMN].astype(float).copy()
    return X, y, featured_df


def build_inference_dataframe(
    payload: Dict[str, Any],
    catalog: Optional[Dict[str, Any]] = None,
) -> pd.DataFrame:
    """Transform a prediction input dictionary into a single-row feature DataFrame."""
    food_name = str(payload.get("food_name", "")).strip()
    category = str(payload.get("category", "")).strip()
    meal_type = str(payload.get("meal_type", "Lunch")).strip()
    weather_condition = str(payload.get("weather_condition", "Sunny")).strip()

    item_info = (catalog or {}).get("items", {}).get(food_name, {})
    cat_info = (catalog or {}).get("categories", {}).get(category, {})
    global_info = (catalog or {}).get("global", {})

    if not category:
        category = item_info.get("category", "Main Course")

    pred_date = pd.to_datetime(payload.get("prediction_date") or pd.Timestamp.today().date())
    day_of_week_num = int(pred_date.day_of_week)
    default_is_weekend = 1 if day_of_week_num >= 5 else 0

    is_weekend = int(payload.get("is_weekend", default_is_weekend))
    is_holiday = int(payload.get("is_holiday", 0))
    promotion_active = int(payload.get("promotion_active", 0))

    default_cost = item_info.get("unit_cost", cat_info.get("unit_cost", global_info.get("unit_cost", 1.50)))
    default_price = item_info.get("selling_price", cat_info.get("selling_price", global_info.get("selling_price", 4.50)))

    unit_cost = float(payload.get("unit_cost", default_cost) or default_cost)
    selling_price = float(payload.get("selling_price", default_price) or default_price)

    row = {
        "food_name": food_name,
        "category": category,
        "meal_type": meal_type,
        "weather_condition": weather_condition,
        "is_weekend": is_weekend,
        "is_holiday": is_holiday,
        "promotion_active": promotion_active,
        "unit_cost": unit_cost,
        "selling_price": selling_price,
        "profit_margin": selling_price - unit_cost,
        "month": int(pred_date.month),
        "day_of_month": int(pred_date.day),
        "day_of_week_num": day_of_week_num,
        "day_sin": float(np.sin(2 * np.pi * day_of_week_num / 7.0)),
        "day_cos": float(np.cos(2 * np.pi * day_of_week_num / 7.0)),
    }
    return pd.DataFrame([row], columns=FEATURE_COLUMNS)


if __name__ == "__main__":
    X_data, y_data, full_df = prepare_training_data(save_processed=True)
    print(f"Loaded & preprocessed {len(full_df)} records.")
    print(f"Feature matrix shape: {X_data.shape}, Target shape: {y_data.shape}")
    print("Feature columns:", FEATURE_COLUMNS)
