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

try:
    health = requests.get(f"{BACKEND_URL}/", timeout=3)
    api_up = health.status_code == 200
except Exception:
    api_up = False

dot_color = "#10b981" if api_up else "#f59e0b"
bg_color = "rgba(16, 185, 129, 0.12)" if api_up else "rgba(245, 158, 11, 0.12)"
border_color = "rgba(16, 185, 129, 0.3)" if api_up else "rgba(245, 158, 11, 0.3)"
label = "FastAPI Online" if api_up else "FastAPI Starting..."

st.markdown(
    f"""
    <style>
        @keyframes pulse {{
            0% {{ box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.6); }}
            70% {{ box-shadow: 0 0 0 6px rgba(16, 185, 129, 0); }}
            100% {{ box-shadow: 0 0 0 0 rgba(16, 185, 129, 0); }}
        }}
        .hero-header {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 10px;
            margin-bottom: 4px;
        }}
        .hero-title {{
            font-size: 2rem;
            font-weight: 700;
            letter-spacing: -0.02em;
            margin: 0;
        }}
        .status-pill {{
            display: inline-flex;
            align-items: center;
            gap: 7px;
            padding: 5px 12px;
            border-radius: 999px;
            background: {bg_color};
            border: 1px solid {border_color};
            font-size: 12px;
            font-weight: 600;
            color: {dot_color};
        }}
        .status-dot {{
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: {dot_color};
            animation: {'pulse 2s infinite' if api_up else 'none'};
        }}
        .metric-card {{
            background: rgba(128, 128, 128, 0.07);
            border: 1px solid rgba(128, 128, 128, 0.18);
            border-radius: 14px;
            padding: 16px 18px;
            text-align: center;
            backdrop-filter: blur(8px);
            margin-bottom: 12px;
        }}
        .metric-label {{
            font-size: 12px;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            opacity: 0.65;
            margin-bottom: 4px;
        }}
        .metric-value {{
            font-size: 1.55rem;
            font-weight: 700;
            letter-spacing: -0.02em;
        }}
        .insight-box {{
            background: rgba(128, 128, 128, 0.05);
            border: 1px solid rgba(128, 128, 128, 0.16);
            border-radius: 14px;
            padding: 18px 20px;
            margin-top: 10px;
        }}
        .footer {{
            text-align: center;
            font-size: 12px;
            opacity: 0.55;
            margin-top: 36px;
            padding-top: 14px;
            border-top: 1px solid rgba(128, 128, 128, 0.15);
        }}
    </style>
    <div class="hero-header">
        <div class="hero-title">📍 Geo Elevation AI</div>
        <div class="status-pill">
            <span class="status-dot"></span>
            {label}
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)
st.caption("Explore latitude, longitude, sea-level height, and AI geographic insights.")

if "selected_place" not in st.session_state:
    st.session_state.selected_place = "Tirupati"

tab1, tab2 = st.tabs(["Place Finder", "Ask Geography AI"])

with tab1:
    st.caption("Quick pick")
    q1, q2, q3, q4 = st.columns(4)
    if q1.button("Tirupati", use_container_width=True):
        st.session_state.selected_place = "Tirupati"
    if q2.button("Ooty", use_container_width=True):
        st.session_state.selected_place = "Ooty"
    if q3.button("Leh", use_container_width=True):
        st.session_state.selected_place = "Leh"
    if q4.button("Hyderabad", use_container_width=True):
        st.session_state.selected_place = "Hyderabad"

    place_name = st.text_input("Enter a city or place name", value=st.session_state.selected_place)
    st.session_state.selected_place = place_name

    if st.button("Get Location & Elevation", type="primary", use_container_width=True):
        if not place_name.strip():
            st.warning("Please enter a place name.")
        else:
            with st.spinner("Fetching coordinates and AI insights via FastAPI..."):
                try:
                    response = requests.post(
                        f"{BACKEND_URL}/geo-info",
                        json={"place_name": place_name},
                        timeout=30
                    )
                    if response.status_code == 200:
                        data = response.json()
                        st.markdown(f"### {data['name']}, {data['admin1']} ({data['country']})")
                        st.caption(f"Model: `{data.get('model', 'unknown')}`")

                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.markdown(
                                f'<div class="metric-card"><div class="metric-label">Latitude</div><div class="metric-value">{data["latitude"]:.4f}°</div></div>',
                                unsafe_allow_html=True,
                            )
                        with col2:
                            st.markdown(
                                f'<div class="metric-card"><div class="metric-label">Longitude</div><div class="metric-value">{data["longitude"]:.4f}°</div></div>',
                                unsafe_allow_html=True,
                            )
                        with col3:
                            st.markdown(
                                f'<div class="metric-card"><div class="metric-label">Sea-Level Height</div><div class="metric-value">{data["elevation_m"]} m</div></div>',
                                unsafe_allow_html=True,
                            )

                        map_df = pd.DataFrame({"lat": [data["latitude"]], "lon": [data["longitude"]]})
                        st.map(map_df, zoom=10)

                        st.markdown('<div class="insight-box">', unsafe_allow_html=True)
                        st.markdown("#### AI Geographic Insight")
                        st.markdown(data["ai_insight"])
                        st.markdown('</div>', unsafe_allow_html=True)
                    else:
                        st.error(response.json().get("detail", response.text))
                except Exception as e:
                    st.error(f"Error connecting to FastAPI: {str(e)}")

with tab2:
    st.subheader("Ask Anything About Places, Coordinates & Elevation")
    user_prompt = st.text_area("Your question", placeholder="e.g., Why does Shimla feel much cooler than Chennai?")
    if st.button("Ask AI", type="primary", use_container_width=True):
        if not user_prompt.strip():
            st.warning("Please enter a question.")
        else:
            with st.spinner("Thinking via FastAPI..."):
                try:
                    response = requests.post(
                        f"{BACKEND_URL}/ask-llm",
                        json={"prompt": user_prompt},
                        timeout=30
                    )
                    if response.status_code == 200:
                        res = response.json()
                        st.caption(f"Model: `{res.get('model', 'unknown')}`")
                        st.markdown('<div class="insight-box">', unsafe_allow_html=True)
                        st.markdown(res["response"])
                        st.markdown('</div>', unsafe_allow_html=True)
                    else:
                        st.error(response.json().get("detail", response.text))
                except Exception as e:
                    st.error(f"Error connecting to FastAPI: {str(e)}")

st.markdown(
    '<div class="footer">FastAPI · Groq LLM · Open-Meteo · Streamlit</div>',
    unsafe_allow_html=True,
)
