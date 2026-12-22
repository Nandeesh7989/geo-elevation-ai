import streamlit as st
import requests
import pandas as pd
from groq import Groq

st.set_page_config(page_title="Geo Elevation AI", page_icon="📍", layout="centered")

st.title("📍 Geo Location & Elevation AI")
st.caption("Find Latitude, Longitude & Sea-Level Height with AI Insights")

api_key = st.secrets.get("GROQ_API_KEY", "")
if not api_key:
    st.error("GROQ_API_KEY is not configured in Streamlit Secrets.")
    st.stop()

client = Groq(api_key=api_key)

@st.cache_data(ttl=300)
def get_available_model(_client):
    models = _client.models.list()
    all_ids = [m.id for m in models.data]
    skip_words = ("whisper", "tts", "orpheus", "guard", "embed", "arabic", "playai")
    chat_models = [m for m in all_ids if not any(w in m.lower() for w in skip_words)]
    preferred = [
        "llama-3.3-70b-versatile",
        "llama-3.1-8b-instant",
        "openai/gpt-oss-120b",
        "openai/gpt-oss-20b",
        "qwen/qwen3-32b",
        "meta-llama/llama-4-scout-17b-16e-instruct",
        "gemma2-9b-it",
        "mixtral-8x7b-32768",
    ]
    for m in preferred:
        if m in chat_models:
            return m
    return chat_models[0] if chat_models else None

active_model = get_available_model(client)
if not active_model:
    st.error("No chat models are available for this Groq API key.")
    st.stop()

st.caption(f"Using model: `{active_model}`")

def fetch_geo_data(place_name: str):
    geo_url = "https://geocoding-api.open-meteo.com/v1/search"
    geo_res = requests.get(geo_url, params={"name": place_name, "count": 1}, timeout=15)
    geo_res.raise_for_status()
    geo_json = geo_res.json()

    if not geo_json.get("results"):
        return None

    top = geo_json["results"][0]
    lat = top["latitude"]
    lon = top["longitude"]

    elev_url = "https://api.open-meteo.com/v1/elevation"
    elev_res = requests.get(elev_url, params={"latitude": lat, "longitude": lon}, timeout=15)
    elev_res.raise_for_status()
    elev_json = elev_res.json()
    elevation = elev_json["elevation"][0] if elev_json.get("elevation") else top.get("elevation", 0.0)

    return {
        "name": top.get("name", place_name),
        "admin1": top.get("admin1", ""),
        "country": top.get("country", ""),
        "latitude": lat,
        "longitude": lon,
        "elevation_m": elevation
    }

tab1, tab2 = st.tabs(["Place Finder", "Ask Geography AI"])

with tab1:
    place_name = st.text_input("Enter a city or place name", value="Tirupati")

    if st.button("Get Location & Elevation", type="primary"):
        if not place_name.strip():
            st.warning("Please enter a place name.")
        else:
            with st.spinner("Fetching coordinates and AI insight..."):
                try:
                    data = fetch_geo_data(place_name)
                    if not data:
                        st.error(f"Place '{place_name}' not found.")
                    else:
                        prompt = (
                            f"Place: {data['name']}, {data['admin1']}, {data['country']}\n"
                            f"Latitude: {data['latitude']}\n"
                            f"Longitude: {data['longitude']}\n"
                            f"Elevation above sea level: {data['elevation_m']} meters\n\n"
                            "Give a concise summary covering:\n"
                            "1. Terrain/altitude characteristic based on this sea-level height\n"
                            "2. Climate or geographic significance\n"
                            "3. One interesting fact or travel tip"
                        )
                        completion = client.chat.completions.create(
                            model=active_model,
                            messages=[
                                {"role": "system", "content": "You are a concise geography and elevation assistant."},
                                {"role": "user", "content": prompt}
                            ],
                            temperature=0.5,
                            max_tokens=300
                        )

                        st.subheader(f"{data['name']}, {data['admin1']} ({data['country']})")
                        col1, col2, col3 = st.columns(3)
                        col1.metric("Latitude", f"{data['latitude']:.4f}°")
                        col2.metric("Longitude", f"{data['longitude']:.4f}°")
                        col3.metric("Sea-Level Height", f"{data['elevation_m']} m")

                        map_df = pd.DataFrame({"lat": [data["latitude"]], "lon": [data["longitude"]]})
                        st.map(map_df, zoom=10)

                        st.markdown("### AI Geographic Insight")
                        st.markdown(completion.choices[0].message.content)
                except Exception as e:
                    st.error(f"Error: {str(e)}")

with tab2:
    st.subheader("Ask Anything About Places, Coordinates & Elevation")
    user_prompt = st.text_area("Your question", placeholder="e.g., Why does Shimla feel much cooler than Chennai?")
    if st.button("Ask AI"):
        if not user_prompt.strip():
            st.warning("Please enter a question.")
        else:
            with st.spinner("Thinking..."):
                try:
                    completion = client.chat.completions.create(
                        model=active_model,
                        messages=[
                            {"role": "system", "content": "You are a helpful geography AI assistant. Keep answers clear and brief."},
                            {"role": "user", "content": user_prompt}
                        ],
                        temperature=0.6,
                        max_tokens=300
                    )
                    st.markdown(completion.choices[0].message.content)
                except Exception as e:
                    st.error(f"Error: {str(e)}")
