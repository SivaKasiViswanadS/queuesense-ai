# Smart Queue Optimizer

### Waiting Time Prediction and Queue Optimization Using Data Science + DSA

---

## Project Overview

The Smart Queue Optimizer is a web application that simulates multiple service counters, predicts customer waiting times using machine learning, and recommends the best counter using a Priority Queue (Min Heap). It demonstrates practical integration of Data Science, Machine Learning, and Data Structures & Algorithms in a single deployable project.

---

## Problem Statement

In real-world queuing scenarios (banks, hospitals, government offices), customers face unpredictable waiting times. Simply choosing the shortest queue doesn't guarantee the shortest wait — different counters have different service speeds and customer complexities. This project solves that by using ML to predict actual waiting times and a Min Heap to efficiently identify the optimal counter.

---

## Objectives

- Predict waiting times using machine learning (not just queue length)
- Implement FIFO queues for realistic customer management
- Use a Min Heap (Priority Queue) to recommend the best counter
- Provide an interactive web dashboard with real-time updates
- Demonstrate a clean, interview-ready technical project

---

## Features

- **ML-Powered Predictions** — Trained on synthetic data with realistic patterns
- **FIFO Queue Simulation** — Add/serve customers at each counter
- **Min Heap Recommendation** — Efficiently finds the best counter
- **Rush Hour Detection** — Alerts with data-backed suggestions
- **Interactive Dashboard** — Real-time updates without page reload
- **Analytics Page** — Historical charts powered by Chart.js
- **Queue Visualization** — Visual FIFO representation per counter
- **SQLite History** — Logs all simulation events and predictions
- **Model Comparison** — Trains both Linear Regression and Random Forest, picks the better model

---

## Technology Stack

| Layer | Technologies |
|-------|-------------|
| Frontend | HTML, CSS, JavaScript, Bootstrap 5, Chart.js |
| Backend | Python, Flask |
| Data Science | Pandas, NumPy, Matplotlib, Scikit-learn |
| ML Models | Linear Regression, Random Forest Regressor |
| DSA | FIFO Queue (collections.deque), Min Heap (heapq) |
| Database | SQLite |
| Model Persistence | Joblib |

---

## Project Architecture

```
smart-queue-optimizer/
├── app.py                    # Flask application
├── train_model.py            # ML training pipeline
├── generate_dataset.py       # Synthetic data generator
├── requirements.txt
├── README.md
├── .gitignore
│
├── data/
│   └── queue_data.csv        # Generated dataset (~1500 rows)
│
├── model/
│   ├── waiting_model.pkl     # Best trained model
│   └── preprocessor.pkl      # Encoders and feature config
│
├── dsa/
│   ├── __init__.py
│   ├── queue_manager.py      # FIFO Queue + Customer class
│   └── priority_queue.py     # Min Heap for recommendations
│
├── templates/
│   ├── index.html            # Dashboard
│   └── analytics.html        # Analytics page
│
├── static/
│   ├── css/style.css
│   └── js/
│       ├── dashboard.js
│       └── analytics.js
│
├── notebooks/
│   └── queue_analysis.ipynb  # EDA notebook
│
└── database/
    └── queue.db              # SQLite (auto-created)
```

---

## Data Science Workflow

1. **Data Generation** — Synthetic dataset with ~1500 rows containing realistic patterns
2. **EDA** — Visualizations, correlation analysis, outlier detection
3. **Feature Engineering** — `is_rush_hour`, categorical encoding via LabelEncoder
4. **Model Training** — Linear Regression vs Random Forest comparison
5. **Evaluation** — MAE, RMSE, R² Score
6. **Deployment** — Best model served via Flask API

---

## Machine Learning Models

### Models Compared

| Model | Description |
|-------|-------------|
| Linear Regression | Simple linear relationship between features and wait time |
| Random Forest Regressor | Ensemble of decision trees capturing non-linear patterns |

### Evaluation Metrics

- **MAE** (Mean Absolute Error) — Average prediction error in minutes
- **RMSE** (Root Mean Squared Error) — Penalizes larger errors more heavily
- **R² Score** — Proportion of variance explained (closer to 1 is better)

The model with the **lower MAE** is automatically selected and saved.

### Data Leakage Prevention

- `actual_wait_time` is **never** used as an input feature
- The same preprocessing pipeline (encoders, feature list) is used for both training and prediction

---

## DSA Implementation

### Why Queue (FIFO)?

Customers at a service counter are served in order of arrival — first come, first served. A FIFO queue is the natural data structure for this:

```python
# Add customer to rear
queue.enqueue(customer)    # O(1)

# Serve customer from front
queue.dequeue()            # O(1)
```

### Why Priority Queue / Min Heap?

After predicting waiting times for all counters, we need to find the counter with the **minimum** waiting time. A Min Heap provides:

```python
# Build from all predictions
heap.build_heap([(14, 1), (11, 2), (8, 3)])    # O(n)

# Get best counter instantly
heap.get_best_counter()  → (8, Counter 3)       # O(1)
```

### Time Complexity

| Operation | Data Structure | Complexity |
|-----------|---------------|-----------|
| `enqueue()` | Queue (deque) | O(1) |
| `dequeue()` | Queue (deque) | O(1) |
| `peek()` | Queue (deque) | O(1) |
| `queue_size()` | Queue (deque) | O(1) |
| `build_heap()` | Min Heap (heapq) | O(n) |
| `insert()` | Min Heap (heapq) | O(log n) |
| `get_best_counter()` | Min Heap (heapq) | O(1) |
| `extract_min()` | Min Heap (heapq) | O(log n) |

### Why Not Simply Choose the Shortest Queue?

The shortest queue may not have the shortest waiting time because:
- Different counters have different service speeds
- Customer service types vary in complexity
- Rush-hour effects impact some counters differently

The ML model considers multiple factors (queue size, service speed, time of day, service type) to predict the actual waiting time, and then the Min Heap efficiently selects the best option.

---

## Dataset Description

**File:** `data/queue_data.csv`

| Column | Type | Description |
|--------|------|-------------|
| `people_in_queue` | int | Number of people waiting (1–19) |
| `avg_service_time` | float | Average service time in minutes (1.0–5.0) |
| `hour` | int | Hour of day (8–20) |
| `day_of_week` | int | Day of week (0=Monday, 6=Sunday) |
| `counter_id` | int | Service counter (1, 2, or 3) |
| `service_type` | str | general, billing, inquiry, complaint |
| `is_weekend` | int | Weekend flag (0 or 1) |
| `actual_wait_time` | float | Target variable — actual wait in minutes |

### Built-in Patterns

- More people × higher service time → higher wait
- Rush hours (12–2 PM, 5–7 PM) → 20–40% increase
- Weekends → slight increase (skeleton staff)
- Counter 3 → slightly faster (0.90x factor)
- Complaints → take 15% longer

---

## Model Evaluation

After running `python train_model.py`, you'll see a comparison like:

```
=======================================================
Model                       MAE     RMSE       R²
-------------------------------------------------------
Linear Regression          x.xxx   x.xxx   x.xxxx
Random Forest              x.xxx   x.xxx   x.xxxx
=======================================================

🏆 Best model: Random Forest (MAE = x.xxx)
```

---

## Installation Instructions

### Prerequisites

- Python 3.10+
- pip

### Setup

```bash
# Clone the repository
git clone <repository-url>
cd smart-queue-optimizer

# Create virtual environment
python -m venv venv
source venv/bin/activate      # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

---

## How to Run

```bash
# Step 1: Generate the dataset
python generate_dataset.py

# Step 2: Train the ML model
python train_model.py

# Step 3: Start the Flask application
python app.py
```

Then open **http://127.0.0.1:5000** in your browser.

### Optional: Run the EDA Notebook

```bash
jupyter notebook notebooks/queue_analysis.ipynb
```

---

## Screenshots

> *Screenshots can be added here after running the application.*

### Dashboard
*[ Dashboard screenshot placeholder ]*

### Queue Visualization
*[ Queue visualization screenshot placeholder ]*

### Analytics
*[ Analytics page screenshot placeholder ]*

---

## Future Improvements

- [ ] Add real-time WebSocket updates instead of polling
- [ ] Implement multiple service types per counter
- [ ] Add user authentication for admin vs customer views
- [ ] Deploy on cloud (Heroku / Railway / Render)
- [ ] Add time-series forecasting for future rush hours
- [ ] Implement A/B testing for different recommendation strategies
- [ ] Add customer feedback loop to improve model accuracy

---

## Interview Explanation

> "The Smart Queue Optimizer predicts waiting times at multiple service counters using machine learning. Each counter is represented using a **FIFO queue** because customers are normally served in arrival order. After predicting waiting times, a **Min Heap** is used to efficiently identify the counter with the minimum waiting time."

### Key Technical Points

1. **Data Science:** Generated synthetic data with realistic patterns, performed EDA, trained and compared ML models
2. **Machine Learning:** Used Random Forest and Linear Regression, evaluated with MAE/RMSE/R², avoided data leakage
3. **DSA — Queue:** FIFO queue with O(1) enqueue/dequeue for customer management
4. **DSA — Min Heap:** Priority queue with O(log n) insert and O(1) minimum access for counter recommendation
5. **Backend:** Flask REST API with proper error handling and input validation
6. **Database:** SQLite for persistent event logging
7. **Frontend:** Interactive dashboard with real-time AJAX updates

### Why Not Simply Select the Shortest Queue?

> "The shortest queue may not always have the shortest waiting time because different counters can have different service speeds and customer service requirements. Therefore, the machine-learning model considers multiple factors before the Min Heap selects the best counter."

---

## License

This project is intended for educational and interview demonstration purposes.
