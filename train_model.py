import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
import pickle
import os

def generate_synthetic_data(n_samples=1000):
    np.random.seed(42)
    
    # Generate random features
    age = np.random.randint(20, 80, n_samples)
    base_hr = np.random.randint(60, 100, n_samples)
    base_bp_sys = np.random.randint(110, 140, n_samples)
    
    current_hr = np.random.randint(50, 130, n_samples)
    current_bp_sys = np.random.randint(90, 180, n_samples)
    current_sugar = np.random.randint(70, 250, n_samples)
    current_spo2 = np.random.randint(85, 100, n_samples)
    
    # Calculate some basic risk logic to create target variable
    risk_score = np.zeros(n_samples)
    
    # Risk factors
    risk_score += np.where((current_hr > 100) | (current_hr < 60), 1, 0)
    risk_score += np.where(np.abs(current_hr - base_hr) > 20, 1, 0)
    risk_score += np.where((current_bp_sys > 140) | (current_bp_sys < 100), 1, 0)
    risk_score += np.where(np.abs(current_bp_sys - base_bp_sys) > 20, 1, 0)
    risk_score += np.where((current_sugar > 140), 1, 0)
    risk_score += np.where((current_spo2 < 95), 1, 0)
    risk_score += np.where((age > 60), 1, 0)
    
    # Map score to risk level: 0 (Low), 1 (Medium), 2 (High)
    target = np.where(risk_score >= 4, 2, np.where(risk_score >= 2, 1, 0))
    
    df = pd.DataFrame({
        'age': age,
        'base_hr': base_hr,
        'base_bp_sys': base_bp_sys,
        'current_hr': current_hr,
        'current_bp_sys': current_bp_sys,
        'current_sugar': current_sugar,
        'current_spo2': current_spo2,
        'risk_level': target
    })
    
    return df

def train_and_save_model():
    print("Generating synthetic dataset...")
    df = generate_synthetic_data()
    
    X = df.drop('risk_level', axis=1)
    y = df['risk_level']
    
    print("Training Random Forest Classifier...")
    model = RandomForestClassifier(n_estimators=50, random_state=42)
    model.fit(X, y)
    
    # Save the model
    with open('model.pkl', 'wb') as f:
        pickle.dump(model, f)
    print("Model saved to model.pkl successfully.")

if __name__ == "__main__":
    train_and_save_model()
