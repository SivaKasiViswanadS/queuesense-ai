import os
import pandas as pd
import numpy as np
import random

def generate_data(num_rows=1500, seed=42):
    np.random.seed(seed)
    random.seed(seed)
    
    data = []
    for _ in range(num_rows):
        hour = random.randint(8, 20)
        day_of_week = random.randint(0, 6)
        is_weekend = 1 if day_of_week >= 5 else 0
        counter_id = random.randint(1, 3)
        service_type = random.choice(['general', 'billing', 'technical'])
        
        # Rush hours: 12-14 (12, 13) and 17-19 (17, 18)
        is_rush_hour = 1 if hour in [12, 13, 17, 18] else 0
        
        # Base people
        people_in_queue = random.randint(0, 20)
        if is_rush_hour:
            people_in_queue = min(20, people_in_queue + random.randint(3, 8))
            
        # Service time
        avg_service_time = random.uniform(1.0, 5.0)
        if service_type == 'technical':
            avg_service_time += random.uniform(1.0, 3.0)
        elif service_type == 'general':
            avg_service_time -= random.uniform(0.0, 1.0)
            
        avg_service_time = max(0.5, avg_service_time)

        # Factor for weekend
        factor = 1.0
        if is_weekend:
            factor = 1.2
            
        wait_time_base = people_in_queue * avg_service_time * factor
        noise = np.random.normal(0, 2.0)
        
        actual_wait_time = wait_time_base + noise
        actual_wait_time = max(0.0, actual_wait_time) # ensure no negative wait times
        
        data.append({
            'people_in_queue': people_in_queue,
            'avg_service_time': avg_service_time,
            'hour': hour,
            'day_of_week': day_of_week,
            'counter_id': counter_id,
            'service_type': service_type,
            'is_weekend': is_weekend,
            'actual_wait_time': actual_wait_time
        })
        
    df = pd.DataFrame(data)
    
    os.makedirs('data', exist_ok=True)
    df.to_csv('data/queue_data.csv', index=False)
    
    print("Dataset generated successfully at data/queue_data.csv")
    print("\nSummary Statistics:")
    print(df.describe())

if __name__ == '__main__':
    generate_data()
