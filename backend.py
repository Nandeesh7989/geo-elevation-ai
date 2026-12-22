import os
from datetime import datetime, timedelta, timezone
import requests
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from groq import Groq

app = FastAPI(title="Geo Elevation AI API")

PLACE_ALIASES = {
    "coorg": "Madikeri",
    "kodagu": "Madikeri",
    "rayalaseema": "Kurnool",
    "coastal andhra": "Visakhapatnam",
    "telangana": "Hyderabad",
    "malnad": "Chikmagalur",
    "bangalore": "Bengaluru",
}

def get_client():
    api_key = os.getenv("GROQ_API_KEY", "")
    if not api_key:
        raise HTTPException(status_code=500, detail="GROQ_API_KEY is not set.")
    return Groq(api_key=api_key)

def pick_chat_model(client):
    models = client.models.list()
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

class PlaceRequest(BaseModel):
    place_name: str

class ChatRequest(BaseModel):
    prompt: str

def fetch_geo_data(place_name: str):
    clean_name = place_name.strip()
    search_name = PLACE_ALIASES.get(clean_name.lower(), clean_name)

    geo_url = "https://geocoding-api.open-meteo.com/v1/search"
    geo_res = requests.get(geo_url, params={"name": search_name, "count": 1}, timeout=15)
    geo_res.raise_for_status()
    geo_json = geo_res.json()

    if not geo_json.get("results"):
        raise HTTPException(status_code=404, detail=f"Place '{place_name}' not found.")

    top = geo_json["results"][0]
    lat = top["latitude"]
    lon = top["longitude"]

    elevation = top.get("elevation", 0.0)
    try:
        elev_url = "https://api.open-meteo.com/v1/elevation"
        elev_res = requests.get(elev_url, params={"latitude": lat, "longitude": lon}, timeout=8)
        if elev_res.status_code == 200:
            elev_json = elev_res.json()
            if elev_json.get("elevation"):
                elevation = elev_json["elevation"][0]
    except Exception:
        pass

    return {
        "name": top.get("name", search_name),
        "admin1": top.get("admin1", ""),
        "country": top.get("country", ""),
        "latitude": lat,
        "longitude": lon,
        "elevation_m": elevation,
    }

def fetch_weather(lat: float, lon: float):
    try:
        url = "https://api.open-meteo.com/v1/forecast"
        params = {
            "latitude": lat,
            "longitude": lon,
            "current": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m",
            "timezone": "auto",
        }
        res = requests.get(url, params=params, timeout=10)
        res.raise_for_status()
        cur = res.json().get("current", {})
        return {
            "temperature_c": cur.get("temperature_2m"),
            "humidity": cur.get("relative_humidity_2m"),
            "precipitation_mm": cur.get("precipitation"),
            "wind_kmh": cur.get("wind_speed_10m"),
        }
    except Exception:
        return {}

def fetch_aqi(lat: float, lon: float):
    try:
        url = "https://air-quality-api.open-meteo.com/v1/air-quality"
        params = {
            "latitude": lat,
            "longitude": lon,
            "current": "us_aqi,pm2_5,pm10",
            "timezone": "auto",
        }
        res = requests.get(url, params=params, timeout=10)
        res.raise_for_status()
        cur = res.json().get("current", {})
        return {
            "us_aqi": cur.get("us_aqi"),
            "pm2_5": cur.get("pm2_5"),
            "pm10": cur.get("pm10"),
        }
    except Exception:
        return {}

def fetch_earthquakes(lat: float, lon: float, radius_km: int = 250, years: int = 5):
    try:
        end_dt = datetime.now(timezone.utc)
        start_dt = end_dt - timedelta(days=365 * years)
        url = "https://earthquake.usgs.gov/fdsnws/event/1/query"
        params = {
            "format": "geojson",
            "starttime": start_dt.strftime("%Y-%m-%d"),
            "endtime": end_dt.strftime("%Y-%m-%d"),
            "latitude": lat,
            "longitude": lon,
            "maxradiuskm": radius_km,
            "minmagnitude": 2.5,
            "orderby": "time",
            "limit": 10,
        }
        res = requests.get(url, params=params, timeout=12)
        res.raise_for_status()
        features = res.json().get("features", [])
        quakes = []
        for f in features:
            props = f.get("properties", {})
            coords = f.get("geometry", {}).get("coordinates", [None, None, None])
            ts = props.get("time")
            date_str = datetime.fromtimestamp(ts / 1000, tz=timezone.utc).strftime("%Y-%m-%d") if ts else "N/A"
            quakes.append({
                "date": date_str,
                "magnitude": props.get("mag"),
                "place": props.get("place", "Unknown"),
                "depth_km": round(coords[2], 1) if coords[2] is not None else None,
                "lat": coords[1],
                "lon": coords[0],
            })
        max_mag = max((q["magnitude"] for q in quakes if q["magnitude"] is not None), default=0.0)
        return {
            "count": len(quakes),
            "max_magnitude": max_mag,
            "radius_km": radius_km,
            "years": years,
            "events": quakes,
        }
    except Exception:
        return {"count": 0, "max_magnitude": 0.0, "radius_km": radius_km, "years": years, "events": []}

@app.get("/")
def health_check():
    return {"status": "ok", "message": "Geo Elevation AI FastAPI backend is running"}

@app.post("/geo-info")
def get_geo_info(data: PlaceRequest):
    try:
        client = get_client()
        active_model = pick_chat_model(client)
        if not active_model:
            raise HTTPException(status_code=500, detail="No chat models available for this Groq key.")

        geo = fetch_geo_data(data.place_name)
        weather = fetch_weather(geo["latitude"], geo["longitude"])
        aqi = fetch_aqi(geo["latitude"], geo["longitude"])
        earthquakes = fetch_earthquakes(geo["latitude"], geo["longitude"])

        prompt = (
            f"Place: {geo['name']}, {geo['admin1']}, {geo['country']}\n"
            f"Coordinates: {geo['latitude']}, {geo['longitude']}\n"
            f"Elevation above sea level: {geo['elevation_m']} meters\n"
            f"Current Weather: {weather}\n"
            f"Air Quality: {aqi}\n"
            f"Earthquakes in past {earthquakes['years']} years within {earthquakes['radius_km']} km: "
            f"{earthquakes['count']} events, max magnitude {earthquakes['max_magnitude']}\n\n"
            "Provide a clear, concise response with these sections:\n"
            "1. **Terrain & Climate Profile**: Based on elevation and coordinates.\n"
            "2. **Disaster Risk Assessment**: Overall risk level (Low/Moderate/High) covering flood/cyclone, landslide, heatwave, and seismic risk.\n"
            "3. **Safety & Travel Tip**: One practical tip and best season to visit."
        )

        completion = client.chat.completions.create(
            model=active_model,
            messages=[
                {"role": "system", "content": "You are a concise geography, climate, and disaster-risk AI assistant."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.45,
            max_tokens=380,
        )

        geo["model"] = active_model
        geo["weather"] = weather
        geo["aqi"] = aqi
        geo["earthquakes"] = earthquakes
        geo["ai_insight"] = completion.choices[0].message.content
        return geo
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/ask-llm")
def ask_llm(query: ChatRequest):
    try:
        client = get_client()
        active_model = pick_chat_model(client)
        if not active_model:
            raise HTTPException(status_code=500, detail="No chat models available for this Groq key.")

        completion = client.chat.completions.create(
            model=active_model,
            messages=[
                {"role": "system", "content": "You are a helpful geography and disaster-risk AI assistant. Keep answers clear and brief."},
                {"role": "user", "content": query.prompt},
            ],
            temperature=0.6,
            max_tokens=320,
        )
        return {"model": active_model, "response": completion.choices[0].message.content}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
