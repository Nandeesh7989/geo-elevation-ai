import os
import requests
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from groq import Groq

app = FastAPI(title="Geo Elevation AI API")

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
        client = get_client()
        active_model = pick_chat_model(client)
        if not active_model:
            raise HTTPException(status_code=500, detail="No chat models available for this Groq key.")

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
            model=active_model,
            messages=[
                {"role": "system", "content": "You are a concise geography and elevation assistant."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.5,
            max_tokens=300
        )

        geo["model"] = active_model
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
                {"role": "system", "content": "You are a helpful geography AI assistant. Keep answers clear and brief."},
                {"role": "user", "content": query.prompt}
            ],
            temperature=0.6,
            max_tokens=300
        )
        return {"model": active_model, "response": completion.choices[0].message.content}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
