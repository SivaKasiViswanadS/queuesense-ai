# Smart Queue Optimizer

## 🌐 Live Demo

🚀 [Open QueueSense AI](https://queuesense-ai-3x1z.onrender.com)

### Waiting Time Prediction and Queue Optimization Using Data Science + DSA

## Project Overview

Smart Queue Optimizer is a web application that simulates multiple service counters and predicts waiting times using machine learning. The system recommends the optimal service counter using a Priority Queue (Min Heap), demonstrating the practical integration of Data Science, Machine Learning, and Data Structures & Algorithms.

## Problem Statement

In real-world scenarios like banks, hospitals, and government offices, customers often face long waiting times and have no way to determine which queue will serve them fastest. Simply choosing the shortest queue may not be optimal because different counters have different service speeds and handle different types of requests.

This project solves this problem by:
- Predicting waiting times using ML models trained on historical patterns
- Recommending the best counter using a Min Heap data structure
- Providing real-time queue visualization and analytics

## Objectives

- Demonstrate practical use of Queue (FIFO) and Priority Queue (Min Heap) data structures
- Build and compare ML models (Linear Regression vs Random Forest) for waiting time prediction
- Create an interactive web dashboard with real-time updates
- Store simulation data in SQLite for analytics
- Detect rush hours and provide actionable suggestions

## Features

- **Queue Simulation**: Interactive FIFO queues for 3 service counters
- **ML Prediction**: Waiting time prediction using trained ML model
- **Smart Recommendation**: Min Heap-based optimal counter selection
- **Rush Hour Detection**: Automatic detection with time suggestions
- **Queue Visualization**: Visual representation of FIFO queues
- **Analytics Dashboard**: Charts and statistics from simulation data
- **SQLite Storage**: Persistent event and prediction logging
- **REST API**: Clean JSON API endpoints

## Technology Stack

| Layer | Technology |
|-------|------------|
| Frontend | HTML, CSS, JavaScript, Bootstrap 5, Chart.js |
| Backend | Python, Flask |
| Data Science | Pandas, NumPy, Matplotlib, Scikit-learn |
| ML Models | Linear Regression, Random Forest Regressor |
| DSA | Queue (FIFO), Priority Queue (Min Heap via heapq) |
| Database | SQLite |
| Model Persistence | Joblib |

## Project Architecture

```mermaid
graph TD
    A[User / Browser] -->|HTTP Requests| B(Flask API)
    B -->|Fetch Queue State| C{Queue Manager<br>FIFO}
    B -->|Feature Vector| D[ML Model<br>Random Forest/LinReg]
    D -->|Wait Time Predictions| E{Priority Queue<br>Min Heap}
    E -->|Optimal Counter ID| B
    B -->|Log Events & Predictions| F[(SQLite Database)]
    B -->|JSON Response| A
```

## Data Science Workflow

1. **Data Generation**: Synthetic dataset with realistic patterns (1500 rows)
2. **EDA**: Exploratory analysis with visualizations in Jupyter notebook
3. **Feature Engineering**: Rush hour flags, service type encoding
4. **Model Training**: Linear Regression and Random Forest comparison
5. **Model Selection**: Automatic selection based on MAE
6. **Deployment**: Model loaded by Flask for real-time predictions

## Machine Learning Models

### Features Used
- `people_in_queue` — Number of people currently waiting
- `avg_service_time` — Average service time at the counter
- `hour` — Current hour of day
- `day_of_week` — Day of week (0=Monday to 6=Sunday)
- `counter_id` — Counter identifier
- `service_type` — Type of service (encoded)
- `is_weekend` — Weekend indicator
- `is_rush_hour` — Rush hour indicator

### Model Comparison

Both Linear Regression and Random Forest Regressor are trained and evaluated using MAE, RMSE, and R² Score. The model with the lower MAE is automatically selected and saved.

## DSA Implementation

### Queue (FIFO)

Each service counter is implemented as a FIFO queue using Python's `collections.deque`.

**Why Queue?** Customers are served in arrival order (First In, First Out), which naturally maps to a Queue data structure.

**Operations:**
| Operation | Time Complexity |
|-----------|----------------|
| enqueue() | O(1) |
| dequeue() | O(1) |
| peek() | O(1) |
| queue_size() | O(1) |

### Priority Queue / Min Heap

A Min Heap (using Python's `heapq`) determines the recommended counter.

**Why Min Heap?** After predicting waiting times for all counters, we need to efficiently find the counter with the minimum predicted wait. A Min Heap provides O(1) access to the minimum element.

**How it works:**
Each counter is inserted as `(predicted_wait_time, counter_id)`. The heap property ensures the minimum is always at the root.

**Operations:**
| Operation | Time Complexity |
|-----------|----------------|
| insert | O(log n) |
| get_minimum | O(1) |
| build_heap | O(n) |

**Why not simply select the shortest queue?**
The shortest queue may not have the shortest waiting time. Different counters have different service speeds and handle different service types. The ML model considers multiple factors (queue length, service time, time of day, service type) to predict actual waiting time, and the Min Heap then selects the truly optimal counter.

## Dataset Description

Synthetic dataset with ~1500 rows containing:
- Queue states at different times and days
- Rush hour patterns (12-2 PM, 5-7 PM)
- Different service types with varying durations
- Random noise for realistic ML training

## Installation & Setup

### Prerequisites
- Python 3.9+
- pip

### Steps

```bash
# Clone the repository
git clone <repo-url>
cd smart-queue-optimizer

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Generate dataset
python generate_dataset.py

# Train ML model
python train_model.py

# Run the application
python app.py
```

Then open http://127.0.0.1:5000 in your browser.

## Screenshots

*(Add screenshots of the dashboard, analytics page, and queue visualization here)*

## Future Improvements

- Real-time data from actual queue sensors
- Multiple service types per counter
- Customer notification system
- Time series forecasting for demand prediction
- Load balancing across counters
- Customer priority levels
- Mobile application

## Interview Explanation

> "The Smart Queue Optimizer predicts waiting times at multiple service counters using machine learning. Each counter is represented using a FIFO queue because customers are normally served in arrival order. After predicting waiting times for all counters, a Min Heap is used to efficiently identify the counter with the minimum waiting time."

**Why not simply select the shortest queue?**

> "The shortest queue may not always have the shortest waiting time because different counters can have different service speeds and customer service requirements. For example, a counter with 3 people but handling complex technical requests may have a longer wait than a counter with 5 people handling quick general inquiries. Therefore, the ML model considers multiple factors — queue length, average service time, time of day, service type — before the Min Heap selects the best counter based on predicted wait time, not just queue length."

## License

This project is created for educational and portfolio purposes.
