"""
app.py
Flask application for the Smart Queue Optimizer.

Loads the trained ML model, manages per-counter FIFO queues,
uses a Min Heap for counter recommendation, and stores simulation
history in SQLite.

Usage:
    python app.py
"""

import os
import random
import sqlite3
from datetime import datetime

import joblib
import numpy as np
import pandas as pd
from flask import Flask, jsonify, render_template, request

from dsa.priority_queue import CounterHeap
from dsa.queue_manager import Customer, ServiceQueue
from train_model import preprocess_features

# ───────────────────────────────────────────────────────────────────
# Configuration
# ───────────────────────────────────────────────────────────────────

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__)

MODEL_PATH = os.path.join(BASE_DIR, "model", "waiting_model.pkl")
PREPROCESSOR_PATH = os.path.join(BASE_DIR, "model", "preprocessor.pkl")
DATA_PATH = os.path.join(BASE_DIR, "data", "queue_data.csv")
DB_DIR = os.path.join(BASE_DIR, "database")
if os.environ.get("VERCEL") == "1":
    DB_PATH = "/tmp/queue.db"
else:
    DB_PATH = os.path.join(DB_DIR, "queue.db")


SERVICE_TYPES = ["general", "billing", "inquiry", "complaint"]
NUM_COUNTERS = 3

# ───────────────────────────────────────────────────────────────────
# Global state
# ───────────────────────────────────────────────────────────────────

model = None
preprocessor = None
historical_df = None

# One ServiceQueue per counter
queues: dict[int, ServiceQueue] = {}
# Min Heap for recommendation
counter_heap = CounterHeap()
# Running totals for analytics
analytics_data = {
    "total_customers_added": 0,
    "total_customers_served": 0,
    "predictions_log": [],  # list of (timestamp, counter_id, predicted_wait)
}


# ───────────────────────────────────────────────────────────────────
# Startup helpers
# ───────────────────────────────────────────────────────────────────

def load_model():
    """Load the trained model and preprocessor. Exit with message if missing."""
    global model, preprocessor
    if not os.path.exists(MODEL_PATH) or not os.path.exists(PREPROCESSOR_PATH):
        print("=" * 60)
        print("❌ Model files not found!")
        print("   Please run:")
        print("     python generate_dataset.py")
        print("     python train_model.py")
        print("=" * 60)
        raise SystemExit(1)
    model = joblib.load(MODEL_PATH)
    preprocessor = joblib.load(PREPROCESSOR_PATH)
    print("✅ Model and preprocessor loaded successfully")


def load_historical_data():
    """Load the training CSV for historical analytics."""
    global historical_df
    if os.path.exists(DATA_PATH):
        historical_df = pd.read_csv(DATA_PATH)
        # Ensure is_rush_hour column exists
        if "is_rush_hour" not in historical_df.columns:
            historical_df["is_rush_hour"] = (
                ((historical_df["hour"] >= 12) & (historical_df["hour"] < 14)) |
                ((historical_df["hour"] >= 17) & (historical_df["hour"] < 19))
            ).astype(int)
        print(f"✅ Historical data loaded ({len(historical_df)} rows)")
    else:
        historical_df = pd.DataFrame()
        print("⚠️  Historical data not found — analytics will be limited")


def init_queues():
    """Create empty service queues for each counter."""
    for cid in range(1, NUM_COUNTERS + 1):
        queues[cid] = ServiceQueue(cid)


def init_db():
    """Create SQLite tables if they don't exist."""
    os.makedirs(DB_DIR, exist_ok=True)
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id TEXT NOT NULL,
            counter_id INTEGER NOT NULL,
            arrival_time TEXT NOT NULL,
            service_type TEXT NOT NULL,
            estimated_service_time REAL NOT NULL
        );
        CREATE TABLE IF NOT EXISTS queue_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_type TEXT NOT NULL,
            customer_id TEXT,
            counter_id INTEGER NOT NULL,
            timestamp TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            counter_id INTEGER NOT NULL,
            predicted_wait REAL NOT NULL,
            people_in_queue INTEGER NOT NULL,
            timestamp TEXT NOT NULL
        );
    """)
    conn.close()


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# ───────────────────────────────────────────────────────────────────
# Prediction and recommendation
# ───────────────────────────────────────────────────────────────────

def predict_wait(counter_id: int, people: int, avg_svc: float) -> float:
    """Predict waiting time for a counter using the loaded ML model."""
    now = datetime.now()
    hour = now.hour
    day_of_week = now.weekday()  # 0=Mon
    is_weekend = 1 if day_of_week >= 5 else 0

    # Determine the most common service type in the queue, default to "general"
    q = queues.get(counter_id)
    if q and not q.is_empty():
        types = [c.service_type for c in q.get_all_customers()]
        stype = max(set(types), key=types.count)
    else:
        stype = "general"

    raw = pd.DataFrame([{
        "people_in_queue": people,
        "avg_service_time": avg_svc,
        "hour": hour,
        "day_of_week": day_of_week,
        "counter_id": counter_id,
        "service_type": stype,
        "is_weekend": is_weekend,
    }])

    processed = preprocess_features(raw, preprocessor["encoders"], fit=False)
    features = processed[preprocessor["feature_cols"]]
    prediction = model.predict(features)[0]

    # Clamp to non-negative and round
    return round(max(prediction, 0.0), 1)


def build_recommendation() -> dict:
    """Re-predict all counters and rebuild the Min Heap."""
    predictions = []
    counter_details = []
    now_str = datetime.now().isoformat()
    conn = get_db()

    for cid in range(1, NUM_COUNTERS + 1):
        q = queues[cid]
        people = q.queue_size()
        avg_svc = q.avg_service_time() if people > 0 else 2.0  # default service time

        pred_wait = predict_wait(cid, people, avg_svc)
        predictions.append((pred_wait, cid))

        # Determine status
        if pred_wait <= 5:
            status = "Fast"
        elif pred_wait <= 12:
            status = "Moderate"
        else:
            status = "Busy"

        counter_details.append({
            "counter_id": cid,
            "people_waiting": people,
            "avg_service_time": avg_svc,
            "predicted_wait": pred_wait,
            "status": status,
            "customers": [
                {
                    "customer_id": c.customer_id,
                    "service_type": c.service_type,
                    "estimated_service_time": c.estimated_service_time,
                }
                for c in q.get_all_customers()
            ],
        })

        # Log prediction to SQLite
        conn.execute(
            "INSERT INTO predictions (counter_id, predicted_wait, people_in_queue, timestamp) "
            "VALUES (?, ?, ?, ?)",
            (cid, pred_wait, people, now_str),
        )

    conn.commit()
    conn.close()

    # Build Min Heap and extract best counter
    counter_heap.build_heap(predictions)
    best = counter_heap.get_best_counter()

    # Store predictions for analytics
    for pred_wait, cid in predictions:
        analytics_data["predictions_log"].append(
            {"timestamp": now_str, "counter_id": cid, "predicted_wait": pred_wait}
        )
    # Keep only last 500 entries
    analytics_data["predictions_log"] = analytics_data["predictions_log"][-500:]

    return {
        "counters": counter_details,
        "recommendation": {
            "counter_id": best[1] if best else 1,
            "predicted_wait": best[0] if best else 0,
        },
        "heap_state": counter_heap.get_all_sorted(),
    }


def detect_rush_hour() -> dict:
    """Detect if it's currently a rush hour and suggest a better time."""
    now = datetime.now()
    hour = now.hour
    is_rush = (12 <= hour < 14) or (17 <= hour < 19)

    result = {"is_rush_hour": is_rush, "current_hour": hour}

    if is_rush and historical_df is not None and not historical_df.empty:
        # Find the next non-rush hour with lower average wait
        hourly_avg = historical_df.groupby("hour")["actual_wait_time"].mean()

        current_avg = hourly_avg.get(hour, 0)
        result["current_avg_wait"] = round(float(current_avg), 1)

        # Look for the nearest future hour with lower wait
        best_hour = None
        best_wait = current_avg
        for h in range(hour + 1, 21):  # up to 8 PM
            if h in hourly_avg.index and hourly_avg[h] < best_wait:
                best_hour = h
                best_wait = hourly_avg[h]
                break

        if best_hour is not None:
            # Format as readable time
            if best_hour == 12:
                time_str = "12:15 PM"
            elif best_hour > 12:
                time_str = f"{best_hour - 12}:15 PM"
            else:
                time_str = f"{best_hour}:15 AM"
            result["suggestion"] = f"Visiting after {time_str} may reduce your waiting time."
            result["suggested_avg_wait"] = round(float(best_wait), 1)
        else:
            result["suggestion"] = None
    else:
        result["suggestion"] = None

    return result


# ───────────────────────────────────────────────────────────────────
# Page routes
# ───────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/analytics")
def analytics_page():
    # Redirect legacy /analytics url to the combined dashboard
    from flask import redirect
    return redirect("/#analytics")

# ───────────────────────────────────────────────────────────────────
# API routes
# ───────────────────────────────────────────────────────────────────

@app.route("/api/queues", methods=["GET"])
def api_queues():
    """Return all counter states, predictions, and recommendation."""
    data = build_recommendation()
    data["rush_hour"] = detect_rush_hour()
    return jsonify(data)


@app.route("/api/customer/add", methods=["POST"])
def api_add_customer():
    """Add a customer to a specific counter's queue."""
    body = request.get_json(silent=True) or {}
    counter_id = body.get("counter_id")

    if counter_id not in range(1, NUM_COUNTERS + 1):
        return jsonify({"error": "Invalid counter_id (1–3)"}), 400

    q = queues[counter_id]
    cust_id = q.next_customer_id()
    stype = body.get("service_type", random.choice(SERVICE_TYPES))
    if stype not in SERVICE_TYPES:
        stype = "general"

    est_time = round(random.uniform(1.0, 5.0), 1)
    now = datetime.now()

    customer = Customer(
        customer_id=cust_id,
        arrival_time=now,
        service_type=stype,
        estimated_service_time=est_time,
    )
    q.enqueue(customer)
    analytics_data["total_customers_added"] += 1

    # Log to SQLite
    conn = get_db()
    conn.execute(
        "INSERT INTO customers (customer_id, counter_id, arrival_time, service_type, estimated_service_time) "
        "VALUES (?, ?, ?, ?, ?)",
        (cust_id, counter_id, now.isoformat(), stype, est_time),
    )
    conn.execute(
        "INSERT INTO queue_events (event_type, customer_id, counter_id, timestamp) "
        "VALUES (?, ?, ?, ?)",
        ("add", cust_id, counter_id, now.isoformat()),
    )
    conn.commit()
    conn.close()

    # Rebuild recommendation
    data = build_recommendation()
    data["rush_hour"] = detect_rush_hour()
    data["message"] = f"Customer {cust_id} added to Counter {counter_id}"
    return jsonify(data)


@app.route("/api/customer/serve", methods=["POST"])
def api_serve_customer():
    """Serve (dequeue) the front customer from a counter."""
    body = request.get_json(silent=True) or {}
    counter_id = body.get("counter_id")

    if counter_id not in range(1, NUM_COUNTERS + 1):
        return jsonify({"error": "Invalid counter_id (1–3)"}), 400

    q = queues[counter_id]
    if q.is_empty():
        return jsonify({"error": f"Counter {counter_id} queue is empty"}), 400

    customer = q.dequeue()
    analytics_data["total_customers_served"] += 1

    # Log to SQLite
    conn = get_db()
    conn.execute(
        "INSERT INTO queue_events (event_type, customer_id, counter_id, timestamp) "
        "VALUES (?, ?, ?, ?)",
        ("serve", customer.customer_id, counter_id, datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()

    data = build_recommendation()
    data["rush_hour"] = detect_rush_hour()
    data["message"] = f"Customer {customer.customer_id} served at Counter {counter_id}"
    return jsonify(data)


@app.route("/api/customer/random", methods=["POST"])
def api_add_random():
    """Add a random customer to a random counter."""
    counter_id = random.randint(1, NUM_COUNTERS)
    q = queues[counter_id]
    cust_id = q.next_customer_id()
    stype = random.choice(SERVICE_TYPES)
    est_time = round(random.uniform(1.0, 5.0), 1)
    now = datetime.now()

    customer = Customer(
        customer_id=cust_id,
        arrival_time=now,
        service_type=stype,
        estimated_service_time=est_time,
    )
    q.enqueue(customer)
    analytics_data["total_customers_added"] += 1

    conn = get_db()
    conn.execute(
        "INSERT INTO customers (customer_id, counter_id, arrival_time, service_type, estimated_service_time) "
        "VALUES (?, ?, ?, ?, ?)",
        (cust_id, counter_id, now.isoformat(), stype, est_time),
    )
    conn.execute(
        "INSERT INTO queue_events (event_type, customer_id, counter_id, timestamp) "
        "VALUES (?, ?, ?, ?)",
        ("add", cust_id, counter_id, now.isoformat()),
    )
    conn.commit()
    conn.close()

    data = build_recommendation()
    data["rush_hour"] = detect_rush_hour()
    data["message"] = f"Customer {cust_id} added to Counter {counter_id}"
    return jsonify(data)


@app.route("/api/reset", methods=["POST"])
def api_reset():
    """Reset all queues and simulation state."""
    for cid in range(1, NUM_COUNTERS + 1):
        queues[cid].clear()
    analytics_data["total_customers_added"] = 0
    analytics_data["total_customers_served"] = 0
    analytics_data["predictions_log"] = []

    data = build_recommendation()
    data["rush_hour"] = detect_rush_hour()
    data["message"] = "All queues reset"
    return jsonify(data)


@app.route("/api/recommendation", methods=["GET"])
def api_recommendation():
    """Return only the recommended counter from the Min Heap."""
    data = build_recommendation()
    return jsonify(data["recommendation"])


@app.route("/api/analytics", methods=["GET"])
def api_analytics():
    """Return analytics data for charts, including live queue state."""
    result = {
        "total_customers_added": analytics_data["total_customers_added"],
        "total_customers_served": analytics_data["total_customers_served"],
    }

    if historical_df is not None and not historical_df.empty:
        # Hourly average waiting time
        hourly = historical_df.groupby("hour")["actual_wait_time"].mean().round(2)
        result["hourly_wait"] = {
            "labels": [f"{h}:00" for h in hourly.index.tolist()],
            "values": hourly.values.tolist(),
        }

        # Counter performance
        counter_perf = historical_df.groupby("counter_id")["actual_wait_time"].mean().round(2)
        result["counter_performance"] = {
            "labels": [f"Counter {c}" for c in counter_perf.index.tolist()],
            "values": counter_perf.values.tolist(),
        }

        # Queue length vs waiting time (binned)
        df_copy = historical_df.copy()
        bins = [0, 3, 6, 9, 12, 15, 20]
        labels_bin = ["1-3", "4-6", "7-9", "10-12", "13-15", "16-20"]
        df_copy["queue_bin"] = pd.cut(
            df_copy["people_in_queue"], bins=bins, labels=labels_bin
        )
        queue_vs_wait = df_copy.groupby("queue_bin", observed=True)["actual_wait_time"].mean().round(2)
        result["queue_vs_wait"] = {
            "labels": queue_vs_wait.index.tolist(),
            "values": queue_vs_wait.values.tolist(),
        }

        # Busiest hour
        busiest_hour = int(hourly.idxmax())
        result["busiest_hour"] = f"{busiest_hour}:00"

        # Fastest counter
        fastest = int(counter_perf.idxmin())
        result["fastest_counter"] = f"Counter {fastest}"

        # Average waiting time
        result["avg_wait"] = round(float(historical_df["actual_wait_time"].mean()), 2)
    else:
        result["hourly_wait"] = {"labels": [], "values": []}
        result["counter_performance"] = {"labels": [], "values": []}
        result["queue_vs_wait"] = {"labels": [], "values": []}
        result["busiest_hour"] = "N/A"
        result["fastest_counter"] = "N/A"
        result["avg_wait"] = 0

    # Current best counter from Min Heap
    best = counter_heap.get_best_counter()
    result["current_best"] = f"Counter {best[1]}" if best else "N/A"

    # Live queue state — current predictions and queue sizes per counter
    live_counters = []
    for cid in range(1, NUM_COUNTERS + 1):
        q = queues[cid]
        people = q.queue_size()
        avg_svc = q.avg_service_time() if people > 0 else 2.0
        pred_wait = predict_wait(cid, people, avg_svc)
        live_counters.append({
            "counter_id": cid,
            "people_waiting": people,
            "predicted_wait": pred_wait,
        })
    result["live_counters"] = live_counters

    # Recent predictions log for the live timeline chart
    result["predictions_log"] = analytics_data["predictions_log"][-60:]

    return jsonify(result)


# ───────────────────────────────────────────────────────────────────
# Application startup
# ───────────────────────────────────────────────────────────────────

def initialize_app():
    """Initialize model, data, queues, and database.
    Called once when the app starts (not on module import).
    """
    load_model()
    load_historical_data()
    init_queues()
    init_db()


if __name__ == "__main__":
    initialize_app()
    print("\n🚀 Smart Queue Optimizer running at http://127.0.0.1:5000\n")
    app.run(debug=True, use_reloader=False, port=5000)
else:
    # When imported by a WSGI server or other module, still initialize
    initialize_app()
