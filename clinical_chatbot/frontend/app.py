"""
Streamlit frontend for Clinical Trial Query Chatbot.
"""
import streamlit as st
import requests
import uuid
from datetime import datetime
import os

# Configuration - backend URL can be overridden via BACKEND_URL env var.
# Render's blueprint injects a bare hostname (e.g. "clinical-chatbot-api.onrender.com"),
# so add the scheme if missing.
API_URL = os.environ.get("BACKEND_URL", "http://localhost:8000").rstrip("/")
if not API_URL.startswith(("http://", "https://")):
    API_URL = f"http://{API_URL}" if os.environ.get("BACKEND_URL_SCHEME") != "https" else f"https://{API_URL}"
if API_URL.startswith("http://") and ".onrender.com" in API_URL:
    API_URL = API_URL.replace("http://", "https://", 1)  # Render enforces HTTPS

# Page config
st.set_page_config(
    page_title="Clinical Trial Query Chatbot",
    page_icon="💊",
    layout="wide"
)

# Custom CSS
st.markdown("""
<style>
    .chat-message {
        padding: 1rem;
        border-radius: 0.5rem;
        margin-bottom: 1rem;
        display: flex;
        flex-direction: column;
    }
    .user-message {
        background-color: #e3f2fd;
        border-left: 4px solid #2196f3;
    }
    .assistant-message {
        background-color: #f5f5f5;
        border-left: 4px solid #4caf50;
    }
    .source-badge {
        font-size: 0.75rem;
        padding: 0.25rem 0.5rem;
        border-radius: 0.25rem;
        background-color: #e0e0e0;
        display: inline-block;
        margin-top: 0.5rem;
    }
    .metrics-card {
        background-color: #fff;
        padding: 1rem;
        border-radius: 0.5rem;
        box-shadow: 0 1px 3px rgba(0,0,0,0.12);
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
if "messages" not in st.session_state:
    st.session_state.messages = []
if "api_available" not in st.session_state:
    st.session_state.api_available = False


def check_api_health():
    """Check if the API is available."""
    try:
        response = requests.get(f"{API_URL}/health", timeout=2)
        return response.status_code == 200
    except:
        return False


def send_message(user_message: str):
    """Send a message to the chatbot API."""
    try:
        response = requests.post(
            f"{API_URL}/chat",
            json={
                "session_id": st.session_state.session_id,
                "user_message": user_message
            },
            timeout=30
        )
        if response.status_code == 200:
            return response.json()
        else:
            return {"error": f"API error: {response.status_code}"}
    except requests.exceptions.ConnectionError:
        return {"error": "Cannot connect to API. Make sure the backend is running."}
    except Exception as e:
        return {"error": str(e)}


def get_metrics(session_id: str = None):
    """Get metrics from the API (per-session or global)."""
    try:
        import time
        import random
        # Use both timestamp and random number for stronger cache-busting
        cache_buster = f"{time.time()}_{random.random()}"
        params = {"session_id": session_id, "_t": cache_buster} if session_id else {"_t": cache_buster}
        # Also add headers to prevent caching
        headers = {
            'Cache-Control': 'no-cache, no-store, must-revalidate',
            'Pragma': 'no-cache',
            'Expires': '0'
        }
        response = requests.get(f"{API_URL}/metrics", params=params, headers=headers, timeout=5)
        if response.status_code == 200:
            return response.json()
    except:
        pass
    return None


# Header
st.title("💊 Clinical Trial Query Chatbot")
st.markdown("Ask questions about clinical trial data from pharmaceutical studies.")

# Sidebar
with st.sidebar:
    st.header("ℹ️ About")
    st.markdown("""
    This chatbot answers questions using:
    - **DOCX**: Label cautions, monitoring guidance, qualitative notes
    - **Excel**: Drug doses, indications, adverse events, severity, outcomes
    """)
    
    st.divider()
    
    st.header("📊 Session Info")
    st.text(f"Session ID: {st.session_state.session_id[:8]}...")
    
    if st.button("🔄 New Session"):
        st.session_state.session_id = str(uuid.uuid4())
        st.session_state.messages = []
        st.rerun()
    
    st.divider()
    
    # Metrics (per-session)
    st.header("📈 Session Metrics")
    metrics = get_metrics(st.session_state.session_id)
    if metrics:
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Turns", metrics.get("total_turns", 0))
            st.metric("Doc Queries", metrics.get("doc_queries", 0))
        with col2:
            st.metric("Clarifications", metrics.get("clarifications_asked", 0))
            st.metric("Excel Queries", metrics.get("excel_queries", 0))
    else:
        st.info("No activity yet")
    
    st.divider()
    
    st.header("💡 Example Questions")
    st.markdown("""
    - What is the dose for Imatinib?
    - What are the adverse events for Pembrolizumab?
    - What are the label cautions for Metformin?
    - What is the indication for Nivolumab?
    - List all drugs
    """)

# Check API availability
api_status = check_api_health()
if not api_status:
    st.error("⚠️ Backend API is not available. Please start the FastAPI server first.")
    st.code("cd clinical_chatbot && uvicorn backend.main:app --reload", language="bash")
    st.stop()

# Display chat messages
for message in st.session_state.messages:
    if message["role"] == "user":
        with st.chat_message("user"):
            st.write(message["content"])
    else:
        with st.chat_message("assistant"):
            st.write(message["content"])
            if "source" in message and message["source"]:
                st.caption(f"📄 Source: {message['source']} | Retrieved: {message.get('retrieved', 0)} items")

# Chat input
if prompt := st.chat_input("Ask about clinical trial data..."):
    # Add user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    with st.chat_message("user"):
        st.write(prompt)
    
    # Get response
    with st.chat_message("assistant"):
        with st.spinner("Searching clinical trial data..."):
            response = send_message(prompt)
        
        if "error" in response:
            st.error(response["error"])
            assistant_message = {
                "role": "assistant",
                "content": f"Error: {response['error']}",
                "source": None,
                "retrieved": 0
            }
        else:
            st.write(response["assistant_message"])
            st.caption(f"📄 Source: {response['source_citation']} | Retrieved: {response['retrieved_count']} items")
            
            assistant_message = {
                "role": "assistant",
                "content": response["assistant_message"],
                "source": response["source_citation"],
                "retrieved": response["retrieved_count"]
            }
        
        st.session_state.messages.append(assistant_message)
    
    # Force a rerun to refresh metrics in sidebar
    st.rerun()

# Footer
st.divider()
st.caption("⚠️ This chatbot provides information retrieval only. It does not provide medical advice. Please consult official prescribing information or a qualified healthcare professional for clinical decisions.")
