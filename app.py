import os
import threading
import time
import socket
import requests
import pandas as pd
import streamlit as st
import uvicorn
from backend import app as fastapi_app

BACKEND_HOST = "127.0.0.1"
BACKEND_PORT = 8000
BACKEND_URL = f"http://{BACKEND_HOST}:{BACKEND_PORT}"

def is_port_open(host, port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex((host, port)) == 0

def start_fastapi():
    os.environ["GROQ_API_KEY"] = st.secrets.get("GROQ_API_KEY", os.getenv("GROQ_API_KEY", ""))
    uvicorn.run(fastapi_app, host=BACKEND_HOST, port=BACKEND_PORT, log_level="warning")

@st.cache_resource
def ensure_backend_running():
    if not is_port_open(BACKEND_HOST, BACKEND_PORT):
        thread = threading.Thread(target=start_fastapi, daemon=True)
        thread.start()
        for _ in range(25):
            if is_port_open(BACKEND_HOST, BACKEND_PORT):
                break
            time.sleep(0.2)
    return True

st.set_page_config(page_title="Geo Elevation AI", page_icon="📍", layout="centered")

api_key = st.secrets.get("GROQ_API_KEY", os.getenv("GROQ_API_KEY", ""))
if not api_key:
    st.error("GROQ_API_KEY is not configured in Streamlit Secrets.")
    st.stop()

ensure_backend_running()

st.title("📍 Geo Location & Elevation AI")
st.caption("Powered by FastAPI + Groq LLM + Streamlit")

try:
    health = requests.get(f"{BACKEND_URL}/", timeout=3)
    api_up = health.status_code == 200
except Exception:
    api_up = False

dot_color = "#10b981" if api_up else "#f59e0b"
bg_color = "rgba(16, 185, 129, 0.1)" if api_up else "rgba(245, 158, 11, 0.1)"
border_color = "rgba(16, 185, 129, 0.25)" if api_up else "rgba(245, 158, 11, 0.25)"
label = "FastAPI Online" if api_up else "FastAPI Starting..."

st.markdown(
    f"""
    <div style="display:inline-flex;align-items:center;gap:6px;padding:4px 10px;
                border-radius:999px;background:{bg_color};border:1px solid {border_color};
                font-size:12px;font-weight:500;color:{dot_color};margin-bottom:12px;">
        <span style="width:7px;height:7px;border-radius:50%;background:{dot_color};display:inline-block;"></span>
        {label}
    </div>
    """,
    unsafe_allow_html=True,
)

tab1, tab2 = st.tabs(["Place Finder", "Ask Geography AI"])

with tab1:
    place_name = st.text_input("Enter a city or place name", value="Tirupati")

    if st.button("Get Location & Elevation", type="primary"):
        if not place_name.strip():
            st.warning("Please enter a place name.")
        else:
            with st.spinner("Calling FastAPI backend..."):
                try:
                    response = requests.post(
                        f"{BACKEND_URL}/geo-info",
                        json={"place_name": place_name},
                        timeout=30
                    )
                    if response.status_code == 200:
                        data = response.json()
                        st.subheader(f"{data['name']}, {data['admin1']} ({data['country']})")
                        st.caption(f"Model: `{data.get('model', 'unknown')}`")

                        col1, col2, col3 = st.columns(3)
                        col1.metric("Latitude", f"{data['latitude']:.4f}°")
                        col2.metric("Longitude", f"{data['longitude']:.4f}°")
                        col3.metric("Sea-Level Height", f"{data['elevation_m']} m")

                        map_df = pd.DataFrame({"lat": [data["latitude"]], "lon": [data["longitude"]]})
                        st.map(map_df, zoom=10)

                        st.markdown("### AI Geographic Insight")
                        st.markdown(data["ai_insight"])
                    else:
                        st.error(response.json().get("detail", response.text))
                except Exception as e:
                    st.error(f"Error connecting to FastAPI: {str(e)}")

with tab2:
    st.subheader("Ask Anything About Places, Coordinates & Elevation")
    user_prompt = st.text_area("Your question", placeholder="e.g., Why does Shimla feel much cooler than Chennai?")
    if st.button("Ask AI"):
        if not user_prompt.strip():
            st.warning("Please enter a question.")
        else:
            with st.spinner("Calling FastAPI backend..."):
                try:
                    response = requests.post(
                        f"{BACKEND_URL}/ask-llm",
                        json={"prompt": user_prompt},
                        timeout=30
                    )
                    if response.status_code == 200:
                        res = response.json()
                        st.caption(f"Model: `{res.get('model', 'unknown')}`")
                        st.markdown(res["response"])
                    else:
                        st.error(response.json().get("detail", response.text))
                except Exception as e:
                    st.error(f"Error connecting to FastAPI: {str(e)}")
