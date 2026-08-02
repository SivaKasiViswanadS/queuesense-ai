import os
import sqlite3
import joblib
import numpy as np
import pandas as pd
from datetime import datetime
from flask import Flask, render_template, jsonify, request

from dsa import QueueManager, CounterHeap, Customer

# --- Configuration & Globals ---
MODEL_PATH = 'model/waiting_model.pkl'
ENCODERS_PATH = 'model/encoders.pkl'
DB_PATH = 'database/queue.db'

# Global ML instances
model = None
encoders = None

# Flask App
app = Flask(__name__)

# Global DSA instances
queue_manager = QueueManager(num_counters=3)
counter_heap = CounterHeap()

# --- Database Setup & Logging ---
def init_db():
    os.makedirs('database', exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS customers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id TEXT NOT NULL,
        counter_id INTEGER NOT NULL,
        service_type TEXT NOT NULL,
        estimated_service_time REAL NOT NULL,
        arrival_time TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS queue_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id TEXT,
        counter_id INTEGER NOT NULL,
        event_type TEXT NOT NULL,
        queue_size INTEGER,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS predictions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        counter_id INTEGER NOT NULL,
        people_in_queue INTEGER,
        predicted_wait REAL,
        is_rush_hour INTEGER,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    conn.commit()
    conn.close()

def log_event(customer_id, counter_id, event_type, queue_size=None):
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('INSERT INTO queue_events (customer_id, counter_id, event_type, queue_size) VALUES (?, ?, ?, ?)',
                  (customer_id, counter_id, event_type, queue_size))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"DB logging error: {e}")

def log_customer(customer_id, counter_id, service_type, est_time, arrival_time):
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('INSERT INTO customers (customer_id, counter_id, service_type, estimated_service_time, arrival_time) VALUES (?, ?, ?, ?, ?)',
                  (customer_id, counter_id, service_type, est_time, arrival_time))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"DB logging error: {e}")

def log_prediction(counter_id, people_in_queue, predicted_wait, is_rush_hour):
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('INSERT INTO predictions (counter_id, people_in_queue, predicted_wait, is_rush_hour) VALUES (?, ?, ?, ?)',
                  (counter_id, people_in_queue, predicted_wait, is_rush_hour))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"DB logging error: {e}")

def get_analytics_data():
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        
        # Average predicted wait
        c.execute('SELECT AVG(predicted_wait) as avg_wait FROM predictions')
        avg_wait = c.fetchone()['avg_wait'] or 0
        
        # Busiest hour (most events)
        c.execute('SELECT strftime(\'%H\', timestamp) as hour, COUNT(*) as cnt FROM queue_events WHERE event_type="add" GROUP BY hour ORDER BY cnt DESC LIMIT 1')
        row = c.fetchone()
        busiest_hour = int(row['hour']) if row else None
        
        # Fastest counter (lowest avg predicted wait)
        c.execute('SELECT counter_id, AVG(predicted_wait) as avg_wait FROM predictions GROUP BY counter_id ORDER BY avg_wait ASC LIMIT 1')
        row = c.fetchone()
        fastest_counter = row['counter_id'] if row else None
        
        # Total customers
        c.execute('SELECT COUNT(*) as total FROM customers')
        total_customers = c.fetchone()['total']
        
        # Hourly data
        c.execute('SELECT strftime(\'%H\', timestamp) as hour, AVG(predicted_wait) as avg_wait FROM predictions GROUP BY hour ORDER BY hour')
        hourly_data = [{'hour': int(r['hour']), 'avg_wait': round(r['avg_wait'], 1)} for r in c.fetchall()]
        
        # Counter performance
        c.execute('SELECT counter_id, AVG(predicted_wait) as avg_wait, COUNT(*) as predictions FROM predictions GROUP BY counter_id ORDER BY counter_id')
        counter_data = [{'counter_id': r['counter_id'], 'avg_wait': round(r['avg_wait'], 1), 'predictions': r['predictions']} for r in c.fetchall()]
        
        # Queue length vs wait
        c.execute('SELECT people_in_queue, AVG(predicted_wait) as avg_wait FROM predictions GROUP BY people_in_queue ORDER BY people_in_queue')
        queue_wait_data = [{'queue_length': r['people_in_queue'], 'avg_wait': round(r['avg_wait'], 1)} for r in c.fetchall()]
        
        conn.close()
        
        return {
            'avg_wait': round(avg_wait, 1),
            'busiest_hour': busiest_hour,
            'fastest_counter': fastest_counter,
            'total_customers': total_customers,
            'hourly_data': hourly_data,
            'counter_data': counter_data,
            'queue_wait_data': queue_wait_data
        }
    except Exception as e:
        print(f"Analytics error: {e}")
        return {'avg_wait': 0, 'busiest_hour': None, 'fastest_counter': None, 'total_customers': 0, 'hourly_data': [], 'counter_data': [], 'queue_wait_data': []}

# --- ML Setup & Prediction ---
def load_model():
    global model, encoders
    if os.path.exists(MODEL_PATH) and os.path.exists(ENCODERS_PATH):
        try:
            model = joblib.load(MODEL_PATH)
            encoders = joblib.load(ENCODERS_PATH)
            print("ML model loaded successfully.")
        except Exception as e:
            print(f"Error loading ML model: {e}")
    else:
        print("WARNING: ML model not found. Run 'python generate_dataset.py' then 'python train_model.py' first.")
        print("The app will run with fallback predictions.")

def predict_wait_time(people_in_queue, avg_service_time, counter_id, service_type='general'):
    """Predict waiting time using the trained ML model."""
    now = datetime.now()
    hour = now.hour
    day_of_week = now.weekday()
    is_weekend = 1 if day_of_week >= 5 else 0
    is_rush_hour = 1 if hour in [12, 13, 17, 18] else 0
    
    if model is None:
        # Fallback: simple estimation
        return max(0, round(people_in_queue * avg_service_time * 0.8, 1))
    
    # Encode service_type using saved encoder
    service_type_encoder = encoders['service_type_encoder']
    try:
        service_type_encoded = service_type_encoder.transform([service_type])[0]
    except ValueError:
        service_type_encoded = 0
    
    feature_names = encoders.get('feature_names', [
        'people_in_queue', 'avg_service_time', 'hour', 'day_of_week',
        'counter_id', 'service_type_encoded', 'is_weekend', 'is_rush_hour'
    ])
    features = pd.DataFrame([[people_in_queue, avg_service_time, hour, day_of_week, 
                               counter_id, service_type_encoded, is_weekend, is_rush_hour]],
                             columns=feature_names)
    
    try:
        prediction = model.predict(features)[0]
        return max(0, round(prediction, 1))  # Never negative, round to 1 decimal
    except Exception as e:
        print(f"Prediction error: {e}")
        return max(0, round(people_in_queue * avg_service_time * 0.8, 1))

# --- Helper Functions ---
def get_rush_hour_info():
    """Detect rush hour and provide suggestions."""
    now = datetime.now()
    hour = now.hour
    is_rush = hour in [12, 13, 17, 18]
    
    info = {'is_rush_hour': is_rush, 'current_hour': hour}
    
    if is_rush:
        # Suggest visiting after rush hour
        if hour in [12, 13]:
            info['suggestion'] = 'Visiting after 2:15 PM may reduce your waiting time.'
            info['rush_period'] = '12 PM - 2 PM (Lunch Rush)'
        else:
            info['suggestion'] = 'Visiting after 7:15 PM may reduce your waiting time.'
            info['rush_period'] = '5 PM - 7 PM (Evening Rush)'
        
        # Estimate wait reduction based on historical patterns
        # During rush: ~40% more wait; after rush: normal
        info['estimated_reduction'] = 'Wait times are typically 30-40% higher during rush hours.'
    
    return info

def get_queue_status(predicted_wait):
    if predicted_wait <= 5:
        return {'label': 'Fast', 'color': 'success'}
    elif predicted_wait <= 12:
        return {'label': 'Moderate', 'color': 'warning'}
    else:
        return {'label': 'Busy', 'color': 'danger'}

def get_full_state():
    """Get complete state of all counters with predictions and recommendation."""
    counters_info = queue_manager.get_all_counters_info()
    rush_info = get_rush_hour_info()
    heap_data = []
    
    for info in counters_info:
        # Determine dominant service type in queue
        customers = info.get('customers', [])
        if customers:
            service_types = [c['service_type'] for c in customers]
            dominant_type = max(set(service_types), key=service_types.count)
        else:
            dominant_type = 'general'
        
        predicted_wait = predict_wait_time(
            people_in_queue=info['people_waiting'],
            avg_service_time=info['avg_service_time'],
            counter_id=info['counter_id'],
            service_type=dominant_type
        )
        
        info['predicted_wait'] = predicted_wait
        info['status'] = get_queue_status(predicted_wait)
        info['dominant_service_type'] = dominant_type
        
        heap_data.append((predicted_wait, info['counter_id']))
        
        # Log prediction
        log_prediction(info['counter_id'], info['people_waiting'], predicted_wait, rush_info['is_rush_hour'])
    
    # Build min heap and get recommendation
    counter_heap.rebuild(heap_data)
    best = counter_heap.get_best_counter()
    
    recommendation = None
    if best:
        recommendation = {
            'counter_id': best[1],
            'predicted_wait': best[0],
            'all_sorted': [{'counter_id': cid, 'predicted_wait': pw} for pw, cid in counter_heap.get_all_sorted()]
        }
    
    return {
        'counters': counters_info,
        'recommendation': recommendation,
        'rush_hour': rush_info,
        'total_served': queue_manager.get_total_customers_served()
    }


# --- Page Routes ---
@app.route('/')
def dashboard():
    return render_template('index.html')

@app.route('/analytics')
def analytics_page():
    return render_template('analytics.html')

# --- API Routes ---
@app.route('/api/queues')
def api_queues():
    return jsonify(get_full_state())

@app.route('/api/customer/add', methods=['POST'])
def api_add_customer():
    data = request.get_json()
    if not data or 'counter_id' not in data:
        return jsonify({'success': False, 'error': 'counter_id is required'}), 400
    
    counter_id = data['counter_id']
    service_type = data.get('service_type', None)
    
    try:
        counter_id = int(counter_id)
    except (ValueError, TypeError):
        return jsonify({'success': False, 'error': 'counter_id must be an integer'}), 400
    
    try:
        customer = queue_manager.add_customer(counter_id, service_type)
        log_customer(customer.customer_id, counter_id, customer.service_type, 
                    customer.estimated_service_time, customer.arrival_time.isoformat())
        log_event(customer.customer_id, counter_id, 'add', 
                 queue_manager.counters[counter_id].queue_size())
        
        state = get_full_state()
        return jsonify({
            'success': True,
            'customer': {
                'customer_id': customer.customer_id,
                'service_type': customer.service_type,
                'estimated_service_time': customer.estimated_service_time
            },
            'state': state
        })
    except ValueError as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/customer/serve', methods=['POST'])
def api_serve_customer():
    data = request.get_json()
    if not data or 'counter_id' not in data:
        return jsonify({'success': False, 'error': 'counter_id is required'}), 400
    
    counter_id = data['counter_id']
    try:
        counter_id = int(counter_id)
    except (ValueError, TypeError):
        return jsonify({'success': False, 'error': 'counter_id must be an integer'}), 400
    
    try:
        customer = queue_manager.serve_customer(counter_id)
        if customer is None:
            return jsonify({'success': False, 'error': 'Queue is empty'}), 400
        
        log_event(customer.customer_id, counter_id, 'serve',
                 queue_manager.counters[counter_id].queue_size())
        
        state = get_full_state()
        return jsonify({
            'success': True,
            'customer': {
                'customer_id': customer.customer_id,
                'service_type': customer.service_type,
                'estimated_service_time': customer.estimated_service_time
            },
            'state': state
        })
    except ValueError as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/customer/random', methods=['POST'])
def api_random_customer():
    try:
        counter_id, customer = queue_manager.add_random_customer()
        log_customer(customer.customer_id, counter_id, customer.service_type,
                    customer.estimated_service_time, customer.arrival_time.isoformat())
        log_event(customer.customer_id, counter_id, 'add',
                 queue_manager.counters[counter_id].queue_size())
        
        state = get_full_state()
        return jsonify({
            'success': True,
            'counter_id': counter_id,
            'customer': {
                'customer_id': customer.customer_id,
                'service_type': customer.service_type,
                'estimated_service_time': customer.estimated_service_time
            },
            'state': state
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/reset', methods=['POST'])
def api_reset():
    queue_manager.reset()
    return jsonify({'success': True, 'message': 'All queues have been reset.', 'state': get_full_state()})

@app.route('/api/recommendation')
def api_recommendation():
    state = get_full_state()
    return jsonify(state['recommendation'])

@app.route('/api/analytics')
def api_analytics():
    data = get_analytics_data()
    # Add current best counter
    state = get_full_state()
    if state['recommendation']:
        data['current_best'] = state['recommendation']['counter_id']
    else:
        data['current_best'] = None
    return jsonify(data)

if __name__ == '__main__':
    # Initialize components
    init_db()
    load_model()
    
    print("\n" + "="*50)
    print("  Smart Queue Optimizer")
    print("="*50)
    print("  Dashboard: http://127.0.0.1:5000")
    print("  Analytics: http://127.0.0.1:5000/analytics")
    print("="*50 + "\n")
    
    # Run the Flask app
    app.run(debug=True, port=5000)
