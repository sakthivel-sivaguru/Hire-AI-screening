
import streamlit as st
import pandas as pd
import plotly.express as px
import os
import json
import time
from datetime import datetime
import random
import string
from google import genai
from google.genai import types

# --- CONFIGURATION & STYLES ---
st.set_page_config(page_title="HireAI - Intelligent Recruitment", page_icon="🎯", layout="wide")

def local_css():
    st.markdown("""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&display=swap');
        
        html, body, [class*="css"] {
            font-family: 'Inter', sans-serif;
        }
        
        .main {
            background-color: #f8fafc;
        }
        
        .stButton>button {
            border-radius: 12px;
            font-weight: 800;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            padding: 0.5rem 2rem;
            transition: all 0.2s;
        }
        
        .stButton>button:hover {
            transform: scale(1.02);
            border-color: #2563eb;
        }
        
        .hireai-card {
            background: white;
            padding: 2rem;
            border-radius: 24px;
            border: 1px solid #e2e8f0;
            box-shadow: 0 4px 6px -1px rgb(0 0 0 / 0.1);
            margin-bottom: 1.5rem;
        }
        
        .hireai-header {
            color: #1e293b;
            font-weight: 800;
            letter-spacing: -1px;
        }
        
        .access-key-box {
            background: #eff6ff;
            border: 2px dashed #3b82f6;
            padding: 1.5rem;
            border-radius: 16px;
            text-align: center;
        }
        </style>
    """, unsafe_allow_html=True)

local_css()

# --- INITIALIZATION ---
if 'candidates' not in st.session_state:
    st.session_state.candidates = []

if 'active_user' not in st.session_state:
    st.session_state.active_user = None

# --- API KEY HANDLING ---
def get_api_key():
    # Try Streamlit Secrets first (standard for Cloud deployment)
    try:
        if "API_KEY" in st.secrets:
            return st.secrets["API_KEY"]
    except:
        pass
    # Fallback to standard environment variable
    return os.environ.get("API_KEY")

api_key = get_api_key()

if not api_key:
    st.error("🔑 **System Configuration Required**")
    st.info("The `API_KEY` environment variable is missing. If you are deploying on Streamlit Cloud, please add it to your App Secrets.")
    st.stop()

# Initialize GenAI Client
client = genai.Client(api_key=api_key)

# --- AI SERVICES ---
def screen_resume_ai(text, job_desc):
    prompt = f"""Acting as a deterministic technical recruiter, analyze this resume against the job requirements.
    Return JSON only.
    Job Requirements: {job_desc}
    Resume: {text}"""
    
    response = client.models.generate_content(
        model='gemini-3-flash-preview',
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type='application/json',
            response_schema={
                'type': 'OBJECT',
                'properties': {
                    'overallScore': {'type': 'INTEGER'},
                    'technicalScore': {'type': 'INTEGER'},
                    'communicationScore': {'type': 'INTEGER'},
                    'summary': {'type': 'STRING'},
                    'strengths': {'type': 'ARRAY', 'items': {'type': 'STRING'}}
                },
                'required': ['overallScore', 'summary', 'technicalScore']
            }
        )
    )
    return json.loads(response.text)

def generate_questions_ai(role):
    response = client.models.generate_content(
        model='gemini-3-flash-preview',
        contents=f"Generate 3 interview questions for a {role} role. Return JSON list of strings.",
        config=types.GenerateContentConfig(
            response_mime_type='application/json',
            response_schema={'type': 'ARRAY', 'items': {'type': 'STRING'}}
        )
    )
    return json.loads(response.text)

# --- UTILS ---
def generate_key():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=4)) + "-" + \
           ''.join(random.choices(string.ascii_uppercase + string.digits, k=4))

# --- UI VIEWS ---
def show_candidate_portal():
    st.markdown('<h1 class="hireai-header">Join HireAI Pipeline</h1>', unsafe_allow_html=True)
    st.write("Complete your application and receive your proctored round access key.")
    
    with st.container():
        col1, col2 = st.columns(2)
        with col1:
            name = st.text_input("Full Name")
            email = st.text_input("Email Address")
            role = st.selectbox("Role", ["Software Engineer", "Data Analyst", "Product Manager"])
        
        with col2:
            resume = st.file_uploader("Upload Resume (Text/PDF)", type=['txt', 'pdf'])
            
        if st.button("SUBMIT APPLICATION"):
            if not name or not email or not resume:
                st.error("Please fill all fields.")
            else:
                with st.spinner("AI Screening in progress..."):
                    # Mock text extraction for simplicity in one-file demo
                    resume_text = resume.read().decode("utf-8", errors="ignore")
                    job_desc = f"Looking for a {role} with technical excellence."
                    analysis = screen_resume_ai(resume_text, job_desc)
                    
                    access_key = generate_key()
                    new_candidate = {
                        "id": str(len(st.session_state.candidates) + 1),
                        "name": name,
                        "email": email,
                        "role": role,
                        "status": "Shortlisted",
                        "accessKey": access_key,
                        "score": analysis['overallScore'],
                        "summary": analysis['summary'],
                        "technical": analysis['technicalScore'],
                        "applied_at": datetime.now().strftime("%Y-%m-%d %H:%M")
                    }
                    st.session_state.candidates.append(new_candidate)
                    
                    st.balloons()
                    st.success("Application Successful!")
                    st.markdown(f"""
                        <div class="access-key-box">
                            <p style="margin:0; font-size: 0.8rem; font-weight: 800; color: #3b82f6; text-transform: uppercase;">Your Private Access Key</p>
                            <h1 style="margin: 0.5rem 0; color: #1d4ed8; font-size: 3rem;">{access_key}</h1>
                            <p style="margin:0; font-size: 0.7rem; color: #64748b;">SAVE THIS KEY. Required for the proctored interview login.</p>
                        </div>
                    """, unsafe_allow_html=True)

def show_hr_dashboard():
    st.markdown('<h1 class="hireai-header">Recruiter Command Center</h1>', unsafe_allow_html=True)
    
    if not st.session_state.candidates:
        st.info("No candidates in pipeline yet.")
        return

    df = pd.DataFrame(st.session_state.candidates)
    
    # Stats
    c1, c2, c3 = st.columns(3)
    c1.metric("Active Pipeline", len(df))
    c2.metric("Avg Score", f"{int(df['score'].mean())}%")
    c3.metric("Top Role", df['role'].mode()[0] if not df.empty else "N/A")

    st.markdown("### Candidate database")
    st.dataframe(df[['name', 'role', 'status', 'score', 'accessKey', 'applied_at']], use_container_width=True)
    
    # Visuals
    col_a, col_b = st.columns(2)
    with col_a:
        fig = px.bar(df, x='name', y='score', color='score', title="Score Distribution", color_continuous_scale="Blues")
        st.plotly_chart(fig, use_container_width=True)
    with col_b:
        fig2 = px.pie(df, names='role', title="Talent Split")
        st.plotly_chart(fig2, use_container_width=True)

def show_interview_room():
    if not st.session_state.active_user:
        st.markdown('<h1 class="hireai-header">Secure Proctoring Portal</h1>', unsafe_allow_html=True)
        key_input = st.text_input("Enter Access Key", placeholder="XXXX-XXXX")
        
        if st.button("VERIFY & ENTER"):
            match = next((c for c in st.session_state.candidates if c['accessKey'] == key_input), None)
            if match:
                st.session_state.active_user = match
                st.rerun()
            else:
                st.error("Invalid Key.")
    else:
        user = st.session_state.active_user
        st.markdown(f'<h1 class="hireai-header">Proctored Round: {user["name"]}</h1>', unsafe_allow_html=True)
        
        st.warning("⚠️ Security Active: Your session is being monitored. Do not switch tabs.")
        
        col_chat, col_feed = st.columns([2, 1])
        
        with col_feed:
            st.camera_input("Identity Verification", key="proctor_cam")
            st.markdown("""
                <div style="background: #1e293b; color: white; padding: 1rem; border-radius: 12px; font-size: 0.7rem;">
                    <b>PROCTOR LOGS:</b><br>
                    - Biometrics: Verified<br>
                    - Audio Spectrum: Stable<br>
                    - Display State: Locked
                </div>
            """, unsafe_allow_html=True)

        with col_chat:
            if 'messages' not in st.session_state:
                st.session_state.messages = [{"role": "assistant", "content": f"Welcome {user['name']}. I am your HireAI interviewer. I will ask 3 questions. Ready?"}]
            
            for msg in st.session_state.messages:
                st.chat_message(msg["role"]).write(msg["content"])
            
            if prompt := st.chat_input("Type your answer..."):
                st.session_state.messages.append({"role": "user", "content": prompt})
                st.chat_message("user").write(prompt)
                
                with st.spinner("Interviewer thinking..."):
                    time.sleep(1) # Simulate AI delay
                    st.session_state.messages.append({"role": "assistant", "content": "Thank you. Your response has been logged for evaluation. Moving to technical analysis."})
                    st.rerun()

# --- MAIN NAVIGATION ---
with st.sidebar:
    st.image("https://api.dicebear.com/7.x/shapes/svg?seed=HireAI", width=100)
    st.markdown('<h2 style="color: #2563eb; font-weight: 900;">HireAI</h2>', unsafe_allow_html=True)
    menu = st.radio("Navigation", ["Candidate Application", "Proctored Interview", "HR Dashboard"])
    
    if st.session_state.active_user:
        if st.sidebar.button("Logout of Session"):
            st.session_state.active_user = None
            st.rerun()

if menu == "Candidate Application":
    show_candidate_portal()
elif menu == "HR Dashboard":
    show_hr_dashboard()
elif menu == "Proctored Interview":
    show_interview_room()
