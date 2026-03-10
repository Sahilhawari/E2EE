"""
Powerful Non-Stop Streamlit App with Auto-Restart
Developer: Darkstar Boii Sahiil
Features: Auto-restart monitoring, Real-time status, Fault tolerance
"""

import streamlit as st
import streamlit.components.v1 as components
import time
import threading
import json
from datetime import datetime
from pathlib import Path
import database as db
import automation_engine

# Page configuration
st.set_page_config(
    page_title="Darkstar E2EE - Powerful Edition",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Premium CSS Styling
custom_css = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800;900&display=swap');

* {
    font-family: 'Outfit', sans-serif !important;
}

/* LIGHT BEAUTIFUL BACKGROUND */
.stApp {
    background: linear-gradient(135deg, #f4f9ff 0%, #e9f3ff 40%, #e1f0ff 100%);
    background-attachment: fixed;
    color: #333 !important;
}

/* MAIN CONTAINER */
.main .block-container {
    background: rgba(255, 255, 255, 0.85);
    border-radius: 28px;
    padding: 40px;
    border: 1px solid rgba(0,0,0,0.06);
    box-shadow: 0 10px 40px rgba(0,0,0,0.08);
}

/* HEADER */
.main-header {
    background: linear-gradient(135deg, #ffffff, #f0f8ff, #e7f3ff);
    border-radius: 25px;
    padding: 50px 25px;
    text-align: center;
    box-shadow: 0 10px 30px rgba(0, 140, 255, 0.12);
    border: 1px solid rgba(0, 140, 255, 0.15);
}

.main-header h1 {
    color: #0077ff;
    font-size: 3rem;
    font-weight: 900;
}

.main-header p {
    color: #005fcc;
    font-size: 1.2rem;
    opacity: 0.85;
}

/* POWER BADGE */
.power-badge {
    background: linear-gradient(135deg, #ff6b6b, #ee5a5a);
    color: white;
    padding: 8px 16px;
    border-radius: 20px;
    font-weight: 700;
    display: inline-block;
    margin-left: 10px;
    animation: pulse 2s infinite;
}

@keyframes pulse {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.7; }
}

/* INPUT FIELDS */
.stTextInput>div>div>input,
.stTextArea>div>div>textarea {
    background: #ffffff;
    border-radius: 12px;
    padding: 14px;
    border: 1.5px solid #cfe4ff;
    color: #333;
    font-size: 1rem;
}

/* BUTTON */
.stButton>button {
    background: linear-gradient(135deg, #009dff 0%, #006bff 100%);
    color: white;
    font-weight: 700;
    font-size: 1.1rem;
    padding: 1rem 2rem;
    border-radius: 14px;
    border: none;
    transition: 0.3s ease;
    box-shadow: 0 10px 20px rgba(0,100,255,0.25);
}

.stButton>button:hover {
    transform: translateY(-3px);
    box-shadow: 0 10px 28px rgba(0,100,255,0.35);
}

/* STATUS INDICATOR */
.status-running {
    background: linear-gradient(135deg, #00c853, #00e676);
    color: white;
    padding: 15px;
    border-radius: 12px;
    text-align: center;
    font-weight: 700;
    animation: glow 1.5s infinite;
}

@keyframes glow {
    0%, 100% { box-shadow: 0 0 5px #00c853; }
    50% { box-shadow: 0 0 20px #00c853, 0 0 30px #00c853; }
}

.status-stopped {
    background: linear-gradient(135deg, #ff5252, #ff1744);
    color: white;
    padding: 15px;
    border-radius: 12px;
    text-align: center;
    font-weight: 700;
}

/* CONSOLE */
.console-output {
    background: #1a1a2e;
    border: 2px solid #00d4ff;
    border-radius: 15px;
    padding: 20px;
    font-family: "Consolas", monospace;
    max-height: 400px;
    color: #00ff88;
    overflow-y: auto;
    box-shadow: 0 10px 25px rgba(0,100,255,0.15);
}

.console-line {
    padding: 8px;
    border-left: 3px solid #00d4ff;
    margin-bottom: 5px;
    background: rgba(0, 212, 255, 0.1);
    border-radius: 4px;
}

.console-line.error {
    border-left-color: #ff5252;
    background: rgba(255, 82, 82, 0.1);
    color: #ff5252;
}

.console-line.success {
    border-left-color: #00ff88;
    background: rgba(0, 255, 136, 0.1);
}

/* METRIC CARDS */
.metric-card {
    background: white;
    border-radius: 16px;
    padding: 20px;
    text-align: center;
    box-shadow: 0 4px 15px rgba(0,0,0,0.08);
    border: 1px solid rgba(0,120,255,0.1);
}

.metric-value {
    font-size: 2.5rem;
    font-weight: 900;
    color: #0077ff;
}

.metric-label {
    font-size: 0.9rem;
    color: #666;
    text-transform: uppercase;
}

/* TABS */
.stTabs [data-baseweb="tab-list"] {
    background: #ffffff;
    border-radius: 16px;
    padding: 8px;
}

.stTabs [data-baseweb="tab"] {
    background: #f4f9ff;
    border-radius: 12px;
    padding: 10px 20px;
    font-weight: 600;
    color: #0077ff;
}

.stTabs [aria-selected="true"] {
    background: #0077ff;
    color: white;
}

/* FOOTER */
.footer {
    text-align: center;
    color: #0077ff;
    font-weight: 800;
    margin-top: 2rem;
    padding: 1.5rem;
}
</style>
"""
st.markdown(custom_css, unsafe_allow_html=True)

# Session state initialization
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
if 'user_id' not in st.session_state:
    st.session_state.user_id = None
if 'username' not in st.session_state:
    st.session_state.username = None
if 'auto_start_checked' not in st.session_state:
    st.session_state.auto_start_checked = False

def get_engine_status(user_id):
    """Get automation engine status"""
    return automation_engine.get_automation_status(user_id)

def is_engine_running(user_id):
    """Check if engine is running"""
    return automation_engine.is_automation_running(user_id)

def start_engine(user_id, config):
    """Start the automation engine"""
    return automation_engine.start_automation(user_id)

def stop_engine(user_id):
    """Stop the automation engine"""
    return automation_engine.stop_automation(user_id)

def login_page():
    """Login and signup page"""
    st.markdown("""
    <div class="main-header">
        <h1>🚀Darkstar Boii Sahiil🚀</h1>
        <p>POWERFUL NON-STOP E2EE AUTOMATION SYSTEM <span class="power-badge">POWER EDITION</span></p>
    </div>
    """, unsafe_allow_html=True)
    
    tab1, tab2 = st.tabs(["Login", "Sign-up"])
    
    with tab1:
        st.markdown("### 🔐 WELCOME BACK!")
        username = st.text_input("USERNAME", key="login_username", placeholder="Enter your username")
        password = st.text_input("PASSWORD", key="login_password", type="password", placeholder="Enter your password")
        
        if st.button("🚀 LOGIN", key="login_btn", use_container_width=True):
            if username and password:
                user_id = db.verify_user(username, password)
                if user_id:
                    st.session_state.logged_in = True
                    st.session_state.user_id = user_id
                    st.session_state.username = username
                    st.success(f"✅ WELCOME BACK, {username.upper()}!")
                    st.rerun()
                else:
                    st.error("❌ INVALID USERNAME OR PASSWORD!")
            else:
                st.warning("⚠️ PLEASE ENTER BOTH USERNAME AND PASSWORD")
    
    with tab2:
        st.markdown("### 📝 CREATE NEW ACCOUNT")
        new_username = st.text_input("CHOOSE USERNAME", key="signup_username", placeholder="Choose a unique username")
        new_password = st.text_input("CHOOSE PASSWORD", key="signup_password", type="password", placeholder="Create a strong password")
        confirm_password = st.text_input("CONFIRM PASSWORD", key="confirm_password", type="password", placeholder="Re-enter your password")
        
        if st.button("✨ CREATE ACCOUNT", key="signup_btn", use_container_width=True):
            if new_username and new_password and confirm_password:
                if new_password == confirm_password:
                    success, message = db.create_user(new_username, new_password)
                    if success:
                        st.success(f"✅ {message} PLEASE LOGIN NOW!")
                    else:
                        st.error(f"❌ {message}")
                else:
                    st.error("❌ PASSWORDS DO NOT MATCH!")
            else:
                st.warning("⚠️ PLEASE FILL ALL FIELDS")

def main_app():
    """Main application page"""
    st.markdown("""
    <div class="main-header">
        <h1>🚀Darkstar Boii Sahiil🚀</h1>
        <p>POWERFUL NON-STOP E2EE AUTOMATION SYSTEM <span class="power-badge">AUTO-RESTART ENABLED</span></p>
    </div>
    """, unsafe_allow_html=True)
    
    # Auto-start check on page load
    if not st.session_state.auto_start_checked and st.session_state.user_id:
        st.session_state.auto_start_checked = True
        should_auto_start = db.get_automation_running(st.session_state.user_id)
        if should_auto_start and not is_engine_running(st.session_state.user_id):
            user_config = db.get_user_config(st.session_state.user_id)
            if user_config and user_config['chat_id']:
                start_engine(st.session_state.user_id, user_config)
                st.toast("🚀 Automation auto-started!", icon="✅")
    
    # Sidebar
    st.sidebar.markdown('<div style="text-align:center; font-size:1.5rem; font-weight:800; color:#0077ff;">👤 USER DASHBOARD</div>', unsafe_allow_html=True)
    st.sidebar.markdown(f"**USERNAME:** {st.session_state.username}")
    st.sidebar.markdown(f"**USER ID:** {st.session_state.user_id}")
    st.sidebar.markdown('<div class="status-running">✅ PREMIUM POWER ACCESS</div>', unsafe_allow_html=True)
    
    if st.sidebar.button("🚪 LOGOUT", use_container_width=True):
        if is_engine_running(st.session_state.user_id):
            stop_engine(st.session_state.user_id)
        
        st.session_state.logged_in = False
        st.session_state.user_id = None
        st.session_state.username = None
        st.session_state.auto_start_checked = False
        st.rerun()
    
    user_config = db.get_user_config(st.session_state.user_id)
    
    if user_config:
        tab1, tab2, tab3 = st.tabs(["⚙️ E2EE SETUP", "🔥 POWER AUTOMATION", "📊 STATUS MONITOR"])
        
        with tab1:
            st.markdown('<div style="font-size:1.5rem; font-weight:700; color:#0077ff; margin-bottom:20px;">END TO END SETTINGS</div>', unsafe_allow_html=True)
            
            col1, col2 = st.columns(2)
            
            with col1:
                chat_id = st.text_input("📱 PASTE E2EE ID", value=user_config['chat_id'],
                                       placeholder="e.g., 10000634210631",
                                       help="Facebook conversation ID from the URL")
                
                name_prefix = st.text_input("📝 NAME PREFIX", value=user_config['name_prefix'],
                                           placeholder="Optional prefix to add before each message")
                
                delay = st.number_input("⏱️ DELAY (SECONDS)", min_value=1, max_value=300,
                                       value=user_config['delay'],
                                       help="Wait time between messages")
            
            with col2:
                cookies = st.text_area("🍪 PASTE FACEBOOK COOKIES",
                                      value="",
                                      placeholder="Paste your Facebook cookies here",
                                      height=120,
                                      help="Your cookies are encrypted and secure")
                
                messages = st.text_area("💬 TYPE MESSAGES (ONE PER LINE)",
                                       value=user_config['messages'],
                                       placeholder="Enter your messages here, one per line",
                                       height=180)
            
            if st.button("💾 SAVE E2EE CONFIG", use_container_width=True):
                final_cookies = cookies if cookies.strip() else user_config['cookies']
                db.update_user_config(
                    st.session_state.user_id,
                    chat_id,
                    name_prefix,
                    delay,
                    final_cookies,
                    messages
                )
                st.success("✅ E2EE CONFIG SAVED SUCCESSFULLY!")
                st.rerun()
        
        with tab2:
            st.markdown('<div style="font-size:1.5rem; font-weight:700; color:#0077ff; margin-bottom:20px;">🚀 POWER AUTOMATION CONTROL</div>', unsafe_allow_html=True)
            
            # Get current engine status
            engine_status = get_engine_status(st.session_state.user_id)
            is_running = is_engine_running(st.session_state.user_id)
            
            # Status metrics
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.markdown('<div class="metric-card">', unsafe_allow_html=True)
                msg_count = engine_status['message_count'] if engine_status else 0
                st.markdown(f'<div class="metric-value">{msg_count}</div>', unsafe_allow_html=True)
                st.markdown('<div class="metric-label">Messages Sent</div>', unsafe_allow_html=True)
                st.markdown('</div>', unsafe_allow_html=True)
            
            with col2:
                st.markdown('<div class="metric-card">', unsafe_allow_html=True)
                status = "🟢 RUNNING" if is_running else "🔴 STOPPED"
                status_class = "status-running" if is_running else "status-stopped"
                st.markdown(f'<div class="{status_class}">{status}</div>', unsafe_allow_html=True)
                st.markdown('</div>', unsafe_allow_html=True)
            
            with col3:
                st.markdown('<div class="metric-card">', unsafe_allow_html=True)
                restart_count = engine_status['restart_count'] if engine_status else 0
                st.markdown(f'<div class="metric-value">{restart_count}</div>', unsafe_allow_html=True)
                st.markdown('<div class="metric-label">Auto-Restarts</div>', unsafe_allow_html=True)
                st.markdown('</div>', unsafe_allow_html=True)
            
            with col4:
                st.markdown('<div class="metric-card">', unsafe_allow_html=True)
                display_chat_id = user_config['chat_id'][:10] + "..." if user_config['chat_id'] and len(user_config['chat_id']) > 10 else user_config['chat_id']
                st.markdown(f'<div class="metric-value" style="font-size:1rem;">{display_chat_id or "NOT SET"}</div>', unsafe_allow_html=True)
                st.markdown('<div class="metric-label">Chat ID</div>', unsafe_allow_html=True)
                st.markdown('</div>', unsafe_allow_html=True)
            
            st.markdown("---")
            
            # Control buttons
            col1, col2 = st.columns(2)
            
            with col1:
                if st.button("▶️ START POWER AUTOMATION", disabled=is_running, use_container_width=True):
                    if user_config['chat_id']:
                        success, msg = start_engine(st.session_state.user_id, user_config)
                        if success:
                            st.success("🚀 POWER AUTOMATION STARTED!")
                            st.toast("Auto-restart enabled - will run non-stop!", icon="⚡")
                            time.sleep(1)
                            st.rerun()
                        else:
                            st.error(f"❌ {msg}")
                    else:
                        st.error("❌ PLEASE SET CHAT ID IN CONFIGURATION FIRST!")
            
            with col2:
                if st.button("⏹️ STOP AUTOMATION", disabled=not is_running, use_container_width=True):
                    stop_engine(st.session_state.user_id)
                    st.warning("⚠️ AUTOMATION STOPPED!")
                    time.sleep(1)
                    st.rerun()
            
            # Live logs
            st.markdown("### 📡 LIVE CONSOLE OUTPUT")
            
            if engine_status and engine_status['logs']:
                logs_html = '<div class="console-output">'
                for log in engine_status['logs'][-40:]:
                    log_class = ""
                    if "ERROR" in log or "error" in log.lower():
                        log_class = "error"
                    elif "✅" in log or "sent" in log.lower():
                        log_class = "success"
                    logs_html += f'<div class="console-line {log_class}">{log}</div>'
                logs_html += '</div>'
                st.markdown(logs_html, unsafe_allow_html=True)
            else:
                st.info("No logs yet. Start automation to see live output.")
            
            if st.button("🔄 REFRESH CONSOLE", use_container_width=True):
                st.rerun()
        
        with tab3:
            st.markdown('<div style="font-size:1.5rem; font-weight:700; color:#0077ff; margin-bottom:20px;">📊 SYSTEM STATUS MONITOR</div>', unsafe_allow_html=True)
            
            engine_status = get_engine_status(st.session_state.user_id)
            is_running = is_engine_running(st.session_state.user_id)
            
            # Detailed status
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("#### 🔄 Automation Status")
                st.json({
                    "Running": is_running,
                    "Message Count": engine_status['message_count'] if engine_status else 0,
                    "Restart Count": engine_status['restart_count'] if engine_status else 0,
                    "Last Message": engine_status['last_message_time'] if engine_status else None
                })
            
            with col2:
                st.markdown("#### 📋 Configuration")
                st.json({
                    "Chat ID": user_config['chat_id'][:15] + "..." if user_config['chat_id'] and len(user_config['chat_id']) > 15 else user_config['chat_id'],
                    "Delay": f"{user_config['delay']}s",
                    "Prefix": user_config['name_prefix'] or "None",
                    "Messages Count": len([m for m in user_config['messages'].split('\n') if m.strip()]) if user_config['messages'] else 0
                })
            
            # Auto-refresh toggle
            if st.checkbox("🔄 Auto-refresh every 5 seconds"):
                time.sleep(5)
                st.rerun()
    
    else:
        st.warning("⚠️ NO CONFIGURATION FOUND. PLEASE REFRESH THE PAGE!")

# Main app logic
if not st.session_state.logged_in:
    login_page()
else:
    main_app()

st.markdown('<div class="footer">MADE WITH ❤️ BY Darkstar Boii Sahiil 🇮🇳 2025 | POWER EDITION</div>', unsafe_allow_html=True)