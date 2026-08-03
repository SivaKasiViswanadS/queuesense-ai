"""
generate_dataset.py
Generates a synthetic dataset for the Smart Queue Optimizer.

Produces ~1500 rows of realistic queue data with patterns:
- More people in queue → higher waiting time
- Higher service time → higher waiting time
- Lunch hours (12–2 PM) and evening rush (5–7 PM) → higher waiting times
- Random noise to prevent unrealistically perfect ML accuracy

Usage:
    python generate_dataset.py
"""

import os
import numpy as np
import pandas as pd

SEED = 42
NUM_ROWS = 1500
OUTPUT_DIR = "data"
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "queue_data.csv")


def generate_dataset():
    np.random.seed(SEED)

    # --- Core features ---
    people_in_queue = np.random.randint(1, 20, size=NUM_ROWS)
    avg_service_time = np.round(np.random.uniform(1.0, 5.0, size=NUM_ROWS), 2)
    hour = np.random.randint(8, 21, size=NUM_ROWS)           # 8 AM – 8 PM
    day_of_week = np.random.randint(0, 7, size=NUM_ROWS)      # 0=Mon … 6=Sun
    counter_id = np.random.choice([1, 2, 3], size=NUM_ROWS)
    service_type = np.random.choice(
        ["general", "billing", "inquiry", "complaint"], size=NUM_ROWS
    )

    # --- Derived features ---
    is_weekend = (day_of_week >= 5).astype(int)
    is_rush_hour = (
        ((hour >= 12) & (hour < 14)) | ((hour >= 17) & (hour < 19))
    ).astype(int)

    # --- Target: actual_wait_time ---
    # Base wait depends on queue size × service time
    base_wait = people_in_queue * avg_service_time

    # Rush-hour adds ~20-40 % overhead
    rush_multiplier = 1.0 + is_rush_hour * np.random.uniform(0.2, 0.4, size=NUM_ROWS)

    # Weekend slightly increases wait (skeleton staff)
    weekend_bonus = is_weekend * np.random.uniform(0.5, 2.0, size=NUM_ROWS)

    # Counter-specific speed factor (counter 3 tends to be faster)
    counter_factor = np.where(counter_id == 1, 1.05,
                     np.where(counter_id == 2, 1.0, 0.90))

    # Service-type complexity
    type_factor = np.where(service_type == "complaint", 1.15,
                  np.where(service_type == "billing", 1.05,
                  np.where(service_type == "inquiry", 0.95, 1.0)))

    # Combine with Gaussian noise
    noise = np.random.normal(0, 1.5, size=NUM_ROWS)
    actual_wait_time = (
        base_wait * rush_multiplier * counter_factor * type_factor
        + weekend_bonus + noise
    )
    # Floor at 1 minute (no negative or zero waits)
    actual_wait_time = np.round(np.maximum(actual_wait_time, 1.0), 2)

    # --- Build DataFrame ---
    df = pd.DataFrame({
        "people_in_queue": people_in_queue,
        "avg_service_time": avg_service_time,
        "hour": hour,
        "day_of_week": day_of_week,
        "counter_id": counter_id,
        "service_type": service_type,
        "is_weekend": is_weekend,
        "is_rush_hour": is_rush_hour,
        "actual_wait_time": actual_wait_time,
    })

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    df.to_csv(OUTPUT_FILE, index=False)
    print(f"✅ Dataset generated: {OUTPUT_FILE}")
    print(f"   Rows: {len(df)}")
    print(f"   Columns: {list(df.columns)}")
    print(f"\nSample rows:")
    print(df.head(10).to_string(index=False))
    print(f"\nDescriptive statistics:")
    print(df.describe().round(2).to_string())


if __name__ == "__main__":
    generate_dataset()
