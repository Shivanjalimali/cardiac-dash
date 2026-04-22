import sqlite3
import hashlib
from datetime import datetime

DB_NAME = "database.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # Create Users Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        )
    ''')

    # Create Patient Profile Table (Baseline Data)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS patient_profile (
            user_id INTEGER PRIMARY KEY,
            full_name TEXT, age INTEGER, gender TEXT, height REAL, weight REAL, blood_group TEXT, contact TEXT,
            heart_condition TEXT, bp_history TEXT, diabetes_history TEXT, cholesterol_history TEXT, family_history TEXT, medications TEXT,
            base_bp_sys INTEGER, base_bp_dia INTEGER, base_hr INTEGER, base_sugar REAL, base_spo2 INTEGER, base_temp REAL,
            location TEXT, season TEXT, initial_symptoms TEXT, exposure TEXT,
            activity TEXT, exercise TEXT, smoking TEXT, alcohol TEXT, sleep TEXT,
            diet_type TEXT, salt TEXT, water TEXT, food_habits TEXT,
            chest_pain TEXT, dizziness TEXT, severity TEXT, duration TEXT,
            stress_level TEXT, relaxation TEXT,
            worst_season TEXT, hospitalization TEXT,
            emergency_contact TEXT, hospital TEXT, past_surgery TEXT,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    ''')

    # Create Health Records Table (Current Input)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS health_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            timestamp DATETIME,
            hr INTEGER, bp_sys INTEGER, bp_dia INTEGER,
            sugar REAL, spo2 INTEGER, temp REAL,
            symptoms TEXT, stress TEXT, activity TEXT, season TEXT,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    ''')

    conn.commit()
    conn.close()

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def create_user(username, password):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)", (username, hash_password(password)))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def authenticate_user(username, password):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM users WHERE username = ? AND password_hash = ?", (username, hash_password(password)))
    user = cursor.fetchone()
    conn.close()
    return user[0] if user else None

def save_patient_profile(user_id, data):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    placeholders = ', '.join(['?'] * len(data))
    columns = ', '.join(data.keys())
    
    # We use REPLACE to allow updating the profile if needed
    query = f"REPLACE INTO patient_profile (user_id, {columns}) VALUES (?, {placeholders})"
    
    cursor.execute(query, [user_id] + list(data.values()))
    conn.commit()
    conn.close()

def get_patient_profile(user_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM patient_profile WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    if row:
        # Get column names
        names = [description[0] for description in cursor.description]
        profile = dict(zip(names, row))
        conn.close()
        return profile
    conn.close()
    return None

def save_health_record(user_id, data):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    data['user_id'] = user_id
    data['timestamp'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    placeholders = ', '.join(['?'] * len(data))
    columns = ', '.join(data.keys())
    
    query = f"INSERT INTO health_records ({columns}) VALUES ({placeholders})"
    cursor.execute(query, list(data.values()))
    conn.commit()
    conn.close()

def get_health_records(user_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM health_records WHERE user_id = ? ORDER BY timestamp DESC", (user_id,))
    rows = cursor.fetchall()
    
    records = []
    if rows:
        names = [description[0] for description in cursor.description]
        for row in rows:
            records.append(dict(zip(names, row)))
    conn.close()
    return records
