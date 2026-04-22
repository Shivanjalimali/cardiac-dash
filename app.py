import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import sqlite3
import pickle
from database import init_db, create_user, authenticate_user, save_patient_profile, get_patient_profile, save_health_record, get_health_records

# Initialize Database
init_db()

# Load ML Model
@st.cache_resource
def load_model():
    try:
        with open('model.pkl', 'rb') as f:
            return pickle.load(f)
    except FileNotFoundError:
        return None

model = load_model()

# Configure Streamlit page
st.set_page_config(page_title="Cardiac Health Dashboard", page_icon="🫀", layout="wide")

# Custom CSS for Dark Gradient Medical Theme & Glassmorphism
st.markdown("""
<style>
    /* Main Background */
    .stApp {
        background: linear-gradient(135deg, #0f2027, #203a43, #2c5364);
        color: #ffffff;
    }
    
    /* Glassmorphism Cards */
    .glass-card {
        background: rgba(255, 255, 255, 0.05);
        backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 15px;
        padding: 20px;
        margin-bottom: 20px;
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
    }
    
    /* Metric styling inside cards */
    .metric-value {
        font-size: 2rem;
        font-weight: bold;
        color: #00d2ff;
    }
    
    .metric-label {
        font-size: 1rem;
        color: #a0aec0;
    }
    
    .status-improved { color: #4ade80; }
    .status-worse { color: #f87171; }
    .status-normal { color: #94a3b8; }
    
    /* Smart Alerts */
    .alert-card {
        background: rgba(239, 68, 68, 0.15);
        border-left: 5px solid #ef4444;
        padding: 15px;
        border-radius: 5px;
        margin-bottom: 15px;
    }
</style>
""", unsafe_allow_html=True)

# Session State Initialization
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.user_id = None
    st.session_state.username = ""

# Helpers
def glass_metric(label, value, delta=None, delta_color="normal"):
    color_class = "status-normal"
    if delta_color == "improved": color_class = "status-improved"
    elif delta_color == "worse": color_class = "status-worse"
    
    delta_html = f"<div class='{color_class}'>{delta}</div>" if delta else ""
    st.markdown(f"""
        <div class="glass-card">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
            {delta_html}
        </div>
    """, unsafe_allow_html=True)


# --- AUTHENTICATION ---
if not st.session_state.logged_in:
    st.markdown("<h1 style='text-align: center;'>🫀 Cardiac Health Platform</h1>", unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
        tab1, tab2 = st.tabs(["Login", "Register"])
        
        with tab1:
            log_user = st.text_input("Username", key="log_user")
            log_pass = st.text_input("Password", type="password", key="log_pass")
            if st.button("Login", use_container_width=True):
                user_id = authenticate_user(log_user, log_pass)
                if user_id:
                    st.session_state.logged_in = True
                    st.session_state.user_id = user_id
                    st.session_state.username = log_user
                    st.success("Logged in successfully!")
                    st.rerun()
                else:
                    st.error("Invalid credentials")
                    
        with tab2:
            reg_user = st.text_input("New Username", key="reg_user")
            reg_pass = st.text_input("New Password", type="password", key="reg_pass")
            if st.button("Register", use_container_width=True):
                if create_user(reg_user, reg_pass):
                    st.success("Registration successful! Please log in.")
                else:
                    st.error("Username already exists.")
        st.markdown("</div>", unsafe_allow_html=True)
    st.stop()


# --- SIDEBAR NAVIGATION ---
st.sidebar.markdown(f"### Welcome, {st.session_state.username}")
page = st.sidebar.radio("Navigation", ["Dashboard", "Registration (Baseline)", "Current Health Input", "History", "AI Insights"])

if st.sidebar.button("Logout"):
    st.session_state.logged_in = False
    st.session_state.user_id = None
    st.session_state.username = ""
    st.rerun()


# Load user data
profile = get_patient_profile(st.session_state.user_id)
records = get_health_records(st.session_state.user_id)
latest_record = records[0] if records else None

# Route to proper page
if not profile and page != "Registration (Baseline)":
    st.warning("⚠️ Please complete your Baseline Registration first.")
    page = "Registration (Baseline)"


# --- 1. REGISTRATION (BASELINE) ---
if page == "Registration (Baseline)":
    st.title("📝 Baseline Registration")
    st.markdown("Please fill out your initial health profile. This serves as your baseline.")
    
    with st.form("baseline_form"):
        st.subheader("1. Basic Patient Information")
        col1, col2, col3 = st.columns(3)
        full_name = col1.text_input("Full Name", value=profile.get('full_name', '') if profile else "")
        age = col2.number_input("Age", min_value=1, max_value=120, value=int(profile.get('age', 30)) if profile else 30)
        gender = col3.selectbox("Gender", ["Male", "Female", "Other"], index=["Male", "Female", "Other"].index(profile.get('gender', 'Male')) if profile else 0)
        
        col4, col5, col6 = st.columns(3)
        height = col4.number_input("Height (cm)", value=float(profile.get('height', 170.0)) if profile else 170.0)
        weight = col5.number_input("Weight (kg)", value=float(profile.get('weight', 70.0)) if profile else 70.0)
        blood_group = col6.selectbox("Blood Group", ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"])
        contact = st.text_input("Contact Number", value=profile.get('contact', '') if profile else "")
        
        st.subheader("2. Medical History")
        heart_condition = st.selectbox("Heart Condition", ["No", "Yes (Specify below)"])
        bp_history = st.selectbox("BP History", ["Normal", "Hypertension", "Hypotension"])
        diabetes_history = st.selectbox("Diabetes History", ["No", "Type 1", "Type 2"])
        cholesterol_history = st.selectbox("Cholesterol", ["Normal", "High"])
        family_history = st.text_input("Family History")
        medications = st.text_area("Current Medications")
        
        st.subheader("3. Initial Health Parameters (Baseline)")
        col7, col8 = st.columns(2)
        base_bp_sys = col7.number_input("Baseline Systolic BP", value=int(profile.get('base_bp_sys', 120)) if profile else 120)
        base_bp_dia = col8.number_input("Baseline Diastolic BP", value=int(profile.get('base_bp_dia', 80)) if profile else 80)
        col9, col10, col11 = st.columns(3)
        base_hr = col9.number_input("Baseline Heart Rate (BPM)", value=int(profile.get('base_hr', 75)) if profile else 75)
        base_sugar = col10.number_input("Baseline Sugar (mg/dL)", value=float(profile.get('base_sugar', 100.0)) if profile else 100.0)
        base_spo2 = col11.number_input("Baseline SpO2 (%)", value=int(profile.get('base_spo2', 98)) if profile else 98)
        base_temp = st.number_input("Baseline Temperature (°F)", value=float(profile.get('base_temp', 98.6)) if profile else 98.6)
        
        st.subheader("4. Seasonal Factors & Lifestyle")
        location = st.text_input("Location")
        season = st.selectbox("Current Season", ["Spring", "Summer", "Autumn", "Winter"])
        initial_symptoms = st.text_input("Baseline Symptoms (if any)")
        exposure = st.text_input("Environmental Exposure (e.g., Cold, Pollution)")
        activity = st.selectbox("Activity Level", ["Sedentary", "Light", "Moderate", "Active", "Very Active"])
        exercise = st.text_input("Exercise Habits")
        smoking = st.selectbox("Smoking", ["No", "Occasional", "Regular"])
        alcohol = st.selectbox("Alcohol", ["No", "Occasional", "Regular"])
        sleep = st.number_input("Average Sleep (hours)", value=float(profile.get('sleep', 7.0)) if profile else 7.0)
        
        st.subheader("5. Diet & Stress")
        diet_type = st.selectbox("Diet Type", ["Vegetarian", "Non-Vegetarian", "Vegan"])
        salt = st.selectbox("Salt Intake", ["Low", "Normal", "High"])
        water = st.number_input("Water Intake (Liters)", value=float(profile.get('water', 2.0)) if profile else 2.0)
        food_habits = st.text_input("Other Food Habits")
        stress_level = st.selectbox("Base Stress Level", ["Low", "Medium", "High"])
        relaxation = st.text_input("Relaxation Methods")
        
        st.subheader("6. Specific Symptoms & Emergency")
        chest_pain = st.selectbox("History of Chest Pain", ["No", "Yes"])
        dizziness = st.selectbox("History of Dizziness", ["No", "Yes"])
        severity = st.selectbox("Severity (if yes)", ["None", "Mild", "Moderate", "Severe"])
        duration = st.text_input("Duration of symptoms")
        worst_season = st.selectbox("Worst Season for Health", ["None", "Spring", "Summer", "Autumn", "Winter"])
        hospitalization = st.text_input("Past Hospitalizations")
        emergency_contact = st.text_input("Emergency Contact Number")
        hospital = st.text_input("Preferred Hospital")
        past_surgery = st.text_input("Past Surgeries")
        
        submit_baseline = st.form_submit_button("Save Baseline Profile")
        if submit_baseline:
            data = {
                'full_name': full_name, 'age': age, 'gender': gender, 'height': height, 'weight': weight,
                'blood_group': blood_group, 'contact': contact, 'heart_condition': heart_condition,
                'bp_history': bp_history, 'diabetes_history': diabetes_history, 'cholesterol_history': cholesterol_history,
                'family_history': family_history, 'medications': medications,
                'base_bp_sys': base_bp_sys, 'base_bp_dia': base_bp_dia, 'base_hr': base_hr,
                'base_sugar': base_sugar, 'base_spo2': base_spo2, 'base_temp': base_temp,
                'location': location, 'season': season, 'initial_symptoms': initial_symptoms,
                'exposure': exposure, 'activity': activity, 'exercise': exercise, 'smoking': smoking,
                'alcohol': alcohol, 'sleep': sleep, 'diet_type': diet_type, 'salt': salt, 'water': water,
                'food_habits': food_habits, 'chest_pain': chest_pain, 'dizziness': dizziness,
                'severity': severity, 'duration': duration, 'stress_level': stress_level,
                'relaxation': relaxation, 'worst_season': worst_season, 'hospitalization': hospitalization,
                'emergency_contact': emergency_contact, 'hospital': hospital, 'past_surgery': past_surgery
            }
            save_patient_profile(st.session_state.user_id, data)
            st.success("Baseline profile saved successfully! You can now navigate to other tabs using the sidebar.")


# --- 2. CURRENT HEALTH INPUT ---
elif page == "Current Health Input":
    st.title("🆕 Log Current Health")
    st.markdown("Enter your latest health parameters to compare with baseline.")
    
    with st.form("current_health_form"):
        col1, col2 = st.columns(2)
        current_hr = col1.number_input("Current Heart Rate", value=int(profile['base_hr']) if profile else 75)
        current_bp_sys = col2.number_input("Current Systolic BP", value=int(profile['base_bp_sys']) if profile else 120)
        current_bp_dia = col1.number_input("Current Diastolic BP", value=int(profile['base_bp_dia']) if profile else 80)
        current_sugar = col2.number_input("Current Sugar", value=float(profile['base_sugar']) if profile else 100.0)
        current_spo2 = col1.number_input("Current SpO2", value=int(profile['base_spo2']) if profile else 98)
        current_temp = col2.number_input("Current Temperature", value=float(profile['base_temp']) if profile else 98.6)
        
        current_symptoms = st.text_input("Current Symptoms (e.g., Chest pain, None)")
        current_stress = st.selectbox("Current Stress Level", ["Low", "Medium", "High"])
        current_activity = st.selectbox("Current Activity Level", ["Sedentary", "Light", "Moderate", "Active", "Very Active"])
        current_season = st.selectbox("Current Season", ["Spring", "Summer", "Autumn", "Winter"])
        
        submit_current = st.form_submit_button("Log Health Data")
        if submit_current:
            data = {
                'hr': current_hr, 'bp_sys': current_bp_sys, 'bp_dia': current_bp_dia,
                'sugar': current_sugar, 'spo2': current_spo2, 'temp': current_temp,
                'symptoms': current_symptoms, 'stress': current_stress,
                'activity': current_activity, 'season': current_season
            }
            save_health_record(st.session_state.user_id, data)
            st.success("Health record added successfully! Check your Dashboard for updates.")


# --- 3. DASHBOARD ---
elif page == "Dashboard":
    st.title("📊 Cardiac Dashboard")
    
    if not latest_record:
        st.info("No current health records found. Please go to 'Current Health Input' to add data.")
    else:
        # Comparison logic
        hr_diff = latest_record['hr'] - profile['base_hr']
        sys_diff = latest_record['bp_sys'] - profile['base_bp_sys']
        dia_diff = latest_record['bp_dia'] - profile['base_bp_dia']
        sugar_diff = latest_record['sugar'] - profile['base_sugar']
        
        # Alerts
        alerts = []
        if latest_record['hr'] > 90: alerts.append("⚠️ High Heart Rate detected (>90 BPM).")
        if latest_record['bp_sys'] > 140 or latest_record['bp_dia'] > 90: alerts.append("⚠️ High Blood Pressure detected.")
        if "chest pain" in latest_record['symptoms'].lower(): alerts.append("🚨 Critical: Chest pain reported!")
        if latest_record['season'] == profile['worst_season']: alerts.append(f"⚠️ Seasonal Risk: It is currently {latest_record['season']}, your identified risk season.")
        
        for alert in alerts:
            st.markdown(f"<div class='alert-card'>{alert}</div>", unsafe_allow_html=True)
            
        # AI Risk Prediction on Dashboard
        if model is not None:
            input_features = pd.DataFrame({
                'age': [profile['age']],
                'base_hr': [profile['base_hr']],
                'base_bp_sys': [profile['base_bp_sys']],
                'current_hr': [latest_record['hr']],
                'current_bp_sys': [latest_record['bp_sys']],
                'current_sugar': [latest_record['sugar']],
                'current_spo2': [latest_record['spo2']]
            })
            prediction = model.predict(input_features)[0]
            
            st.markdown("### AI Risk Assessment")
            if prediction == 0:
                st.success("🟢 **Risk Level: LOW** - Your current health parameters align well with safe limits.")
            elif prediction == 1:
                st.warning("🟡 **Risk Level: MEDIUM** - Some anomalies detected. Consider observing your symptoms closely.")
            else:
                st.error("🔴 **Risk Level: HIGH** - Critical deviations from your baseline detected. Please consult a doctor.")

        
        st.markdown("### Current vs Baseline Comparison")
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            color = "worse" if hr_diff > 10 else ("improved" if hr_diff < -5 else "normal")
            sign = "+" if hr_diff > 0 else ""
            glass_metric("Heart Rate", f"{latest_record['hr']} BPM", f"{sign}{hr_diff} from baseline", color)
            
        with col2:
            color = "worse" if sys_diff > 10 else "normal"
            sign = "+" if sys_diff > 0 else ""
            glass_metric("Blood Pressure", f"{latest_record['bp_sys']}/{latest_record['bp_dia']}", f"{sign}{sys_diff} sys from baseline", color)
            
        with col3:
            color = "worse" if sugar_diff > 20 else "normal"
            sign = "+" if sugar_diff > 0 else ""
            glass_metric("Blood Sugar", f"{latest_record['sugar']}", f"{sign}{sugar_diff} mg/dL", color)
            
        with col4:
            glass_metric("SpO2", f"{latest_record['spo2']}%", f"{latest_record['spo2'] - profile['base_spo2']}%")

        # Trend Charts
        if len(records) > 0:
            st.markdown("### Health Trends")
            df = pd.DataFrame(records)
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df = df.sort_values('timestamp')
            
            c1, c2 = st.columns(2)
            with c1:
                fig_hr = px.line(df, x='timestamp', y='hr', title='Heart Rate Trend', template='plotly_dark')
                # Add baseline
                fig_hr.add_hline(y=profile['base_hr'], line_dash="dash", line_color="green", annotation_text="Baseline")
                st.plotly_chart(fig_hr, use_container_width=True)
                
            with c2:
                fig_bp = go.Figure()
                fig_bp.add_trace(go.Scatter(x=df['timestamp'], y=df['bp_sys'], name='Systolic'))
                fig_bp.add_trace(go.Scatter(x=df['timestamp'], y=df['bp_dia'], name='Diastolic'))
                fig_bp.update_layout(title='Blood Pressure Trend', template='plotly_dark')
                fig_bp.add_hline(y=profile['base_bp_sys'], line_dash="dash", line_color="red", annotation_text="Base Sys")
                st.plotly_chart(fig_bp, use_container_width=True)


# --- 4. HISTORY ---
elif page == "History":
    st.title("📜 History")
    if records:
        df = pd.DataFrame(records)
        df = df[['timestamp', 'hr', 'bp_sys', 'bp_dia', 'sugar', 'spo2', 'temp', 'symptoms', 'stress', 'activity']]
        st.dataframe(df, use_container_width=True)
    else:
        st.info("No records found.")


# --- 5. AI INSIGHTS ---
elif page == "AI Insights":
    st.title("🤖 AI Insights")
    st.markdown("Using our Machine Learning model to predict risk levels based on your combined baseline and current health.")
    
    if not latest_record:
        st.warning("No current records to analyze. Please add a health record.")
    else:
        if model is None:
            st.error("Model file not found! Please ensure train_model.py has been run.")
        else:
            # Prepare data
            # Features: age, base_hr, base_bp_sys, current_hr, current_bp_sys, current_sugar, current_spo2
            input_features = pd.DataFrame({
                'age': [profile['age']],
                'base_hr': [profile['base_hr']],
                'base_bp_sys': [profile['base_bp_sys']],
                'current_hr': [latest_record['hr']],
                'current_bp_sys': [latest_record['bp_sys']],
                'current_sugar': [latest_record['sugar']],
                'current_spo2': [latest_record['spo2']]
            })
            
            prediction = model.predict(input_features)[0]
            
            st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
            st.markdown("### Risk Prediction")
            
            if prediction == 0:
                st.success("🟢 **Risk Level: LOW**")
                st.markdown("Your current health parameters align well with safe limits. Keep maintaining your healthy lifestyle!")
            elif prediction == 1:
                st.warning("🟡 **Risk Level: MEDIUM**")
                st.markdown("Some anomalies detected. Consider observing your symptoms closely and resting. Ensure you stick to your prescribed diet and medications.")
            else:
                st.error("🔴 **Risk Level: HIGH**")
                st.markdown("Critical deviations from your baseline detected. It is highly recommended to seek medical attention or consult your doctor.")
            
            st.markdown("</div>", unsafe_allow_html=True)
            
            # Display feature inputs
            st.markdown("#### Analyzed Features")
            st.table(input_features)
