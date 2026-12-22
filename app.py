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

def get_altitude_tier(elevation_m):
    if elevation_m < 100:
        return "Coastal / Lowland", "#38bdf8"
    elif elevation_m < 600:
        return "Plains / Plateau Base", "#34d399"
    elif elevation_m < 1500:
        return "Upland / Mild Hills", "#fbbf24"
    elif elevation_m < 2500:
        return "Hill Station", "#a78bfa"
    else:
        return "High Altitude / Alpine", "#f87171"

def get_aqi_label(aqi):
    if aqi is None:
        return "N/A"
    if aqi <= 50:
        return "Good"
    elif aqi <= 100:
        return "Moderate"
    elif aqi <= 150:
        return "Sensitive"
    elif aqi <= 200:
        return "Unhealthy"
    return "Very Unhealthy"

def render_metric_card(label, value, sub=""):
    sub_html = f'<div class="metric-sub">{sub}</div>' if sub else ""
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )

st.set_page_config(page_title="GeoPulse | Real-Time Geo Intelligence", page_icon="🌍", layout="centered")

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
            70% {{ box-shadow: 0 0 0 7px rgba(16, 185, 129, 0); }}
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
            font-size: 2.3rem;
            font-weight: 800;
            letter-spacing: -0.04em;
            margin: 0;
            background: linear-gradient(90deg, #38bdf8, #818cf8, #34d399);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }}
        .hero-subtitle {{
            font-size: 0.95rem;
            opacity: 0.72;
            margin-top: 2px;
            margin-bottom: 16px;
        }}
        .status-pill {{
            display: inline-flex;
            align-items: center;
            gap: 7px;
            padding: 5px 13px;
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
            border-radius: 16px;
            padding: 15px 12px;
            text-align: center;
            backdrop-filter: blur(8px);
            margin-bottom: 12px;
        }}
        .metric-label {{
            font-size: 11px;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            opacity: 0.65;
            margin-bottom: 4px;
        }}
        .metric-value {{
            font-size: 1.45rem;
            font-weight: 700;
            letter-spacing: -0.02em;
        }}
        .metric-sub {{
            font-size: 11px;
            opacity: 0.6;
            margin-top: 2px;
        }}
        .tier-badge {{
            display: inline-block;
            padding: 4px 11px;
            border-radius: 999px;
            font-size: 12px;
            font-weight: 600;
            margin-bottom: 10px;
            border: 1px solid rgba(128, 128, 128, 0.25);
        }}
        .insight-box {{
            background: rgba(128, 128, 128, 0.05);
            border: 1px solid rgba(128, 128, 128, 0.16);
            border-radius: 16px;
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
        <div class="hero-title">🌍 GeoPulse</div>
        <div class="status-pill">
            <span class="status-dot"></span>
            {label}
        </div>
    </div>
    <div class="hero-subtitle">
        Real-Time Elevation, Climate &amp; Seismic Intelligence
    </div>
    """,
    unsafe_allow_html=True,
)

if "selected_place" not in st.session_state:
    st.session_state.selected_place = "Munnar"
if "history" not in st.session_state:
    st.session_state.history = []

tab1, tab2, tab3 = st.tabs(["Place Finder & Risk", "Compare Elevation", "Ask Geography AI"])

with tab1:
    st.caption("Nature & Hill Stations")
    n1, n2, n3, n4 = st.columns(4)
    if n1.button("Munnar", use_container_width=True):
        st.session_state.selected_place = "Munnar"
    if n2.button("Coorg", use_container_width=True):
        st.session_state.selected_place = "Madikeri"
    if n3.button("Leh", use_container_width=True):
        st.session_state.selected_place = "Leh"
    if n4.button("Manali", use_container_width=True):
        st.session_state.selected_place = "Manali"

    st.caption("Pleasant Climate Cities")
    c1, c2, c3, c4 = st.columns(4)
    if c1.button("Bengaluru", use_container_width=True):
        st.session_state.selected_place = "Bengaluru"
    if c2.button("Ooty", use_container_width=True):
        st.session_state.selected_place = "Ooty"
    if c3.button("Araku Valley", use_container_width=True):
        st.session_state.selected_place = "Araku Valley"
    if c4.button("Shillong", use_container_width=True):
        st.session_state.selected_place = "Shillong"

    st.caption("Regions")
    r1, r2, r3, r4 = st.columns(4)
    if r1.button("Rayalaseema", use_container_width=True):
        st.session_state.selected_place = "Kurnool"
    if r2.button("Coastal Andhra", use_container_width=True):
        st.session_state.selected_place = "Visakhapatnam"
    if r3.button("Telangana", use_container_width=True):
        st.session_state.selected_place = "Hyderabad"
    if r4.button("Malnad", use_container_width=True):
        st.session_state.selected_place = "Chikmagalur"

    place_name = st.text_input("Enter any city, hill station, or place", value=st.session_state.selected_place)
    st.session_state.selected_place = place_name

    if st.button("Analyze Location & Risk", type="primary", use_container_width=True):
        if not place_name.strip():
            st.warning("Please enter a place name.")
        else:
            with st.spinner("Fetching elevation, weather, AQI, USGS seismic history & AI risk via FastAPI..."):
                try:
                    response = requests.post(
                        f"{BACKEND_URL}/geo-info",
                        json={"place_name": place_name},
                        timeout=40,
                    )
                    if response.status_code == 200:
                        data = response.json()
                        elev_m = data["elevation_m"]
                        elev_ft = round(elev_m * 3.28084, 1)
                        tier_label, tier_color = get_altitude_tier(elev_m)
                        weather = data.get("weather", {})
                        aqi = data.get("aqi", {})
                        quakes = data.get("earthquakes", {})

                        entry = f"{data['name']} ({elev_m} m)"
                        if entry not in st.session_state.history:
                            st.session_state.history.insert(0, entry)
                            st.session_state.history = st.session_state.history[:5]

                        st.markdown(f"### {data['name']}, {data['admin1']} ({data['country']})")
                        st.markdown(
                            f'<span class="tier-badge" style="color:{tier_color};background:rgba(128,128,128,0.08);">{tier_label}</span>',
                            unsafe_allow_html=True,
                        )
                        st.caption(f"AI Model: `{data.get('model', 'unknown')}`")

                        col1, col2, col3 = st.columns(3)
                        with col1:
                            render_metric_card("Latitude", f"{data['latitude']:.4f}°", "North / South")
                        with col2:
                            render_metric_card("Longitude", f"{data['longitude']:.4f}°", "East / West")
                        with col3:
                            render_metric_card("Sea-Level Height", f"{elev_m} m", f"{elev_ft} ft above MSL")

                        st.markdown("#### Live Weather & Air Quality")
                        w1, w2, w3, w4 = st.columns(4)
                        with w1:
                            temp = weather.get("temperature_c")
                            render_metric_card("Temp", f"{temp}°C" if temp is not None else "N/A", "Current")
                        with w2:
                            hum = weather.get("humidity")
                            render_metric_card("Humidity", f"{hum}%" if hum is not None else "N/A", "Relative")
                        with w3:
                            wind = weather.get("wind_kmh")
                            render_metric_card("Wind", f"{wind} km/h" if wind is not None else "N/A", "10m speed")
                        with w4:
                            us_aqi = aqi.get("us_aqi")
                            render_metric_card("US AQI", f"{us_aqi}" if us_aqi is not None else "N/A", get_aqi_label(us_aqi))

                        map_df = pd.DataFrame({"lat": [data["latitude"]], "lon": [data["longitude"]]})
                        st.map(map_df, zoom=9)

                        st.markdown(f"#### Seismic History (Past {quakes.get('years', 5)} Years · {quakes.get('radius_km', 250)} km radius)")
                        q1, q2 = st.columns(2)
                        with q1:
                            render_metric_card("Recorded Quakes", str(quakes.get("count", 0)), "Magnitude >= 2.5 (USGS)")
                        with q2:
                            max_m = quakes.get("max_magnitude", 0.0)
                            render_metric_card("Max Magnitude", f"{max_m:.1f}" if max_m else "None", "Highest recorded")

                        events = quakes.get("events", [])
                        if events:
                            q_df = pd.DataFrame(events)[["date", "magnitude", "depth_km", "place"]]
                            st.dataframe(q_df, use_container_width=True, hide_index=True)
                        else:
                            st.success("No recorded earthquakes (M >= 2.5) within 250 km in the past 5 years.")

                        st.markdown('<div class="insight-box">', unsafe_allow_html=True)
                        st.markdown("#### AI Terrain & Disaster Risk Assessment")
                        st.markdown(data["ai_insight"])
                        st.markdown('</div>', unsafe_allow_html=True)
                    else:
                        st.error(response.json().get("detail", response.text))
                except Exception as e:
                    st.error(f"Error connecting to FastAPI: {str(e)}")

    if st.session_state.history:
        st.caption("Recent searches: " + " · ".join(st.session_state.history))

with tab2:
    st.subheader("Compare Two Places Side-by-Side")
    col_a, col_b = st.columns(2)
    place_a = col_a.text_input("First place", value="Ooty", key="cmp_a")
    place_b = col_b.text_input("Second place", value="Bengaluru", key="cmp_b")

    if st.button("Compare Elevations", type="primary", use_container_width=True):
        with st.spinner("Comparing via FastAPI..."):
            try:
                res_a = requests.post(f"{BACKEND_URL}/geo-info", json={"place_name": place_a}, timeout=40)
                res_b = requests.post(f"{BACKEND_URL}/geo-info", json={"place_name": place_b}, timeout=40)
                if res_a.status_code == 200 and res_b.status_code == 200:
                    da, db = res_a.json(), res_b.json()
                    diff = abs(da["elevation_m"] - db["elevation_m"])
                    higher = da["name"] if da["elevation_m"] >= db["elevation_m"] else db["name"]

                    c1, c2 = st.columns(2)
                    with c1:
                        render_metric_card(da["name"], f"{da['elevation_m']} m", f"{da['latitude']:.3f}°, {da['longitude']:.3f}°")
                    with c2:
                        render_metric_card(db["name"], f"{db['elevation_m']} m", f"{db['latitude']:.3f}°, {db['longitude']:.3f}°")

                    st.info(f"**{higher}** is **{diff:.1f} meters** ({diff * 3.28084:.1f} ft) higher above sea level.")

                    chart_df = pd.DataFrame({
                        "Place": [da["name"], db["name"]],
                        "Elevation (m)": [da["elevation_m"], db["elevation_m"]],
                    }).set_index("Place")
                    st.bar_chart(chart_df)
                else:
                    st.error("Could not find one or both places. Please check the spelling.")
            except Exception as e:
                st.error(f"Error connecting to FastAPI: {str(e)}")

with tab3:
    st.subheader("Ask Anything About Geography, Climate & Disasters")
    user_prompt = st.text_area("Your question", placeholder="e.g., Why is Leh more prone to flash floods than Bengaluru?")
    if st.button("Ask AI", type="primary", use_container_width=True):
        if not user_prompt.strip():
            st.warning("Please enter a question.")
        else:
            with st.spinner("Thinking via FastAPI..."):
                try:
                    response = requests.post(
                        f"{BACKEND_URL}/ask-llm",
                        json={"prompt": user_prompt},
                        timeout=30,
                    )
                    if response.status_code == 200:
                        res = response.json()
                        st.caption(f"AI Model: `{res.get('model', 'unknown')}`")
                        st.markdown('<div class="insight-box">', unsafe_allow_html=True)
                        st.markdown(res["response"])
                        st.markdown('</div>', unsafe_allow_html=True)
                    else:
                        st.error(response.json().get("detail", response.text))
                except Exception as e:
                    st.error(f"Error connecting to FastAPI: {str(e)}")

st.markdown(
    '<div class="footer">GeoPulse · FastAPI · Groq LLM · Open-Meteo · USGS Earthquake API · Streamlit</div>',
    unsafe_allow_html=True,
)
