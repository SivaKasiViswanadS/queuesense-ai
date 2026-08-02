import os
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import joblib

def train_and_evaluate():
    # Load data
    df = pd.read_csv('data/queue_data.csv')
    
    # Feature Engineering
    df['is_rush_hour'] = df['hour'].apply(lambda x: 1 if x in [12, 13, 17, 18] else 0)
    
    encoder = LabelEncoder()
    df['service_type_encoded'] = encoder.fit_transform(df['service_type'])
    
    features = [
        'people_in_queue', 'avg_service_time', 'hour', 'day_of_week', 
        'counter_id', 'service_type_encoded', 'is_weekend', 'is_rush_hour'
    ]
    
    X = df[features]
    y = df['actual_wait_time']
    
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    # Train Linear Regression
    lr_model = LinearRegression()
    lr_model.fit(X_train, y_train)
    lr_preds = lr_model.predict(X_test)
    
    lr_mae = mean_absolute_error(y_test, lr_preds)
    lr_rmse = np.sqrt(mean_squared_error(y_test, lr_preds))
    lr_r2 = r2_score(y_test, lr_preds)
    
    # Train Random Forest
    rf_model = RandomForestRegressor(n_estimators=100, random_state=42)
    rf_model.fit(X_train, y_train)
    rf_preds = rf_model.predict(X_test)
    
    rf_mae = mean_absolute_error(y_test, rf_preds)
    rf_rmse = np.sqrt(mean_squared_error(y_test, rf_preds))
    rf_r2 = r2_score(y_test, rf_preds)
    
    print("--- Linear Regression Results ---")
    print(f"MAE:  {lr_mae:.4f}")
    print(f"RMSE: {lr_rmse:.4f}")
    print(f"R²:   {lr_r2:.4f}\n")
    
    print("--- Random Forest Results ---")
    print(f"MAE:  {rf_mae:.4f}")
    print(f"RMSE: {rf_rmse:.4f}")
    print(f"R²:   {rf_r2:.4f}\n")
    
    # Select best model (lower MAE)
    best_model = None
    best_name = ""
    
    if rf_mae < lr_mae:
        best_model = rf_model
        best_name = "RandomForestRegressor"
        print(f"Selected Best Model: {best_name} (MAE: {rf_mae:.4f})")
    else:
        best_model = lr_model
        best_name = "LinearRegression"
        print(f"Selected Best Model: {best_name} (MAE: {lr_mae:.4f})")
        
    # Save model and encoders
    os.makedirs('model', exist_ok=True)
    joblib.dump(best_model, 'model/waiting_model.pkl')
    
    encoders_dict = {
        'service_type_encoder': encoder,
        'feature_names': features
    }
    joblib.dump(encoders_dict, 'model/encoders.pkl')
    print("Model and encoders saved to model/ directory.")

if __name__ == '__main__':
    train_and_evaluate()
