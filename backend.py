import os
import requests
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from groq import Groq

app = FastAPI(title="Geo Elevation AI API")

api_key = os.getenv("GROQ_API_KEY", "YOUR_GROQ_API_KEY")
client = Groq(api_key=api_key)

class PlaceRequest(BaseModel):
    place_name: str

class ChatRequest(BaseModel):
    prompt: str

def fetch_geo_data(place_name: str):
    geo_url = "https://geocoding-api.open-meteo.com/v1/search"
    geo_res = requests.get(geo_url, params={"name": place_name, "count": 1}, timeout=15)
    geo_res.raise_for_status()
    geo_json = geo_res.json()

    if not geo_json.get("results"):
        raise HTTPException(status_code=404, detail=f"Place '{place_name}' not found.")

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

@app.get("/")
def health_check():
    return {"status": "ok", "message": "Geo Elevation AI FastAPI backend is running"}

@app.post("/geo-info")
def get_geo_info(data: PlaceRequest):
    try:
        geo = fetch_geo_data(data.place_name)

        prompt = (
            f"Place: {geo['name']}, {geo['admin1']}, {geo['country']}\n"
            f"Latitude: {geo['latitude']}\n"
            f"Longitude: {geo['longitude']}\n"
            f"Elevation above sea level: {geo['elevation_m']} meters\n\n"
            "Give a concise summary covering:\n"
            "1. Terrain/altitude characteristic based on this sea-level height\n"
            "2. Climate or geographic significance\n"
            "3. One interesting fact or travel tip"
        )

        completion = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {"role": "system", "content": "You are a concise geography and elevation assistant."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.5,
            max_tokens=300
        )

        geo["ai_insight"] = completion.choices[0].message.content
        return geo
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/ask-llm")
def ask_llm(query: ChatRequest):
    try:
        completion = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {"role": "system", "content": "You are a helpful geography AI assistant. Keep answers clear and brief."},
                {"role": "user", "content": query.prompt}
            ],
            temperature=0.6,
            max_tokens=300
        )
        return {"response": completion.choices[0].message.content}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))