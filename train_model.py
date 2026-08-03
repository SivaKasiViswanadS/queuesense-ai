"""
train_model.py
Trains ML models (Linear Regression and Random Forest) to predict queue
waiting times, compares them, and saves the best model.

Usage:
    python train_model.py

Outputs:
    model/waiting_model.pkl   — best-performing model
    model/preprocessor.pkl    — encoders + feature list for consistent preprocessing
"""

import os
import warnings

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder

warnings.filterwarnings("ignore")

SEED = 42
DATA_PATH = "data/queue_data.csv"
MODEL_DIR = "model"
MODEL_PATH = os.path.join(MODEL_DIR, "waiting_model.pkl")
PREPROCESSOR_PATH = os.path.join(MODEL_DIR, "preprocessor.pkl")


# ───────────────────────────────────────────────────────────────────
# Shared preprocessing — imported by app.py for prediction consistency
# ───────────────────────────────────────────────────────────────────

def preprocess_features(df: pd.DataFrame, encoders: dict, fit: bool = False) -> pd.DataFrame:
    """Apply feature engineering and encoding to a DataFrame.

    Args:
        df:       Raw feature DataFrame.
        encoders: Dict of LabelEncoders keyed by column name.
        fit:      If True, fit the encoders on the data (training time).
                  If False, transform only (prediction time).

    Returns:
        DataFrame with engineered features ready for the model.
    """
    df = df.copy()

    # Create is_rush_hour if not present
    if "is_rush_hour" not in df.columns:
        df["is_rush_hour"] = (
            ((df["hour"] >= 12) & (df["hour"] < 14)) |
            ((df["hour"] >= 17) & (df["hour"] < 19))
        ).astype(int)

    # Encode categorical columns
    categorical_cols = ["service_type"]
    for col in categorical_cols:
        if col not in df.columns:
            continue
        if fit:
            le = LabelEncoder()
            df[col] = le.fit_transform(df[col])
            encoders[col] = le
        else:
            le = encoders.get(col)
            if le is not None:
                # Handle unseen labels gracefully
                known = set(le.classes_)
                df[col] = df[col].apply(
                    lambda x, _known=known, _le=le: x if x in _known else _le.classes_[0]
                )
                df[col] = le.transform(df[col])

    return df


# ───────────────────────────────────────────────────────────────────
# Training pipeline
# ───────────────────────────────────────────────────────────────────

def train():
    # Load dataset
    if not os.path.exists(DATA_PATH):
        print(f"❌ Dataset not found at {DATA_PATH}")
        print("   Run:  python generate_dataset.py")
        return

    df = pd.read_csv(DATA_PATH)
    print(f"📊 Loaded dataset: {df.shape[0]} rows, {df.shape[1]} columns\n")

    # Define features (never include actual_wait_time as input)
    feature_cols = [
        "people_in_queue", "avg_service_time", "hour",
        "day_of_week", "counter_id", "service_type",
        "is_weekend", "is_rush_hour",
    ]
    target_col = "actual_wait_time"

    # Feature engineering
    encoders: dict = {}
    df = preprocess_features(df, encoders, fit=True)

    X = df[feature_cols]
    y = df[target_col]

    # Train / test split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=SEED
    )
    print(f"Train size: {len(X_train)}, Test size: {len(X_test)}\n")

    # Train models
    models = {
        "Linear Regression": LinearRegression(),
        "Random Forest": RandomForestRegressor(
            n_estimators=100, max_depth=12, random_state=SEED
        ),
    }

    results = {}
    for name, mdl in models.items():
        mdl.fit(X_train, y_train)
        y_pred = mdl.predict(X_test)

        mae = mean_absolute_error(y_test, y_pred)
        rmse = np.sqrt(mean_squared_error(y_test, y_pred))
        r2 = r2_score(y_test, y_pred)

        results[name] = {"model": mdl, "MAE": mae, "RMSE": rmse, "R²": r2}

    # Print comparison
    print("=" * 55)
    print(f"{'Model':<25} {'MAE':>8} {'RMSE':>8} {'R²':>8}")
    print("-" * 55)
    for name, metrics in results.items():
        print(f"{name:<25} {metrics['MAE']:>8.3f} {metrics['RMSE']:>8.3f} {metrics['R²']:>8.4f}")
    print("=" * 55)

    # Select best model by lowest MAE
    best_name = min(results, key=lambda n: results[n]["MAE"])
    best_model = results[best_name]["model"]
    print(f"\n🏆 Best model: {best_name} (MAE = {results[best_name]['MAE']:.3f})\n")

    # Save model and preprocessor
    os.makedirs(MODEL_DIR, exist_ok=True)

    joblib.dump(best_model, MODEL_PATH)
    print(f"💾 Model saved to {MODEL_PATH}")

    preprocessor = {
        "encoders": encoders,
        "feature_cols": feature_cols,
    }
    joblib.dump(preprocessor, PREPROCESSOR_PATH)
    print(f"💾 Preprocessor saved to {PREPROCESSOR_PATH}")


if __name__ == "__main__":
    train()
