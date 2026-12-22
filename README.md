# 📍 Geo Elevation AI

A full-stack geographic intelligence and disaster-risk dashboard built with **FastAPI**, **Streamlit**, **Groq LLM**, **Open-Meteo APIs**, and the **USGS Earthquake API**.

It fetches real-time coordinates, sea-level elevation, live weather, air quality (AQI), and 5-year historical seismic activity for any location, then generates concise terrain and disaster-risk insights using an AI model.

## Live App
Click here to open the app: [Open Geo Elevation AI](https://geo-elevation-ai-7bujucztdbddkzvy37zwzt.streamlit.app/)

*(Both the Streamlit frontend and the FastAPI backend run together in a single deployment on Streamlit Community Cloud.)*

---

## Features

- **Location & Elevation Lookup:** Fetches latitude, longitude, and exact elevation above sea level (in meters and feet) using Open-Meteo Geocoding and Elevation APIs.
- **Altitude Tier Classification:** Automatically categorizes locations into *Coastal / Lowland*, *Plains / Plateau Base*, *Upland / Mild Hills*, *Hill Station*, or *High Altitude / Alpine*.
- **Live Weather & Air Quality (AQI):** Displays current temperature, relative humidity, wind speed, and US AQI rating via Open-Meteo Weather and Air Quality APIs.
- **5-Year Seismic History:** Queries the **USGS Earthquake API** for recorded earthquakes (`M >= 2.5`) within a 250 km radius over the past 5 years, showing event count, maximum magnitude, depth, date, and location.
- **AI Terrain & Disaster Risk Assessment:** Uses **Groq LLM** (with automatic chat-model detection) to analyze elevation, weather, and seismic data and deliver a structured risk assessment (*Low / Moderate / High*) covering flood/cyclone, landslide, heatwave, and seismic risks, plus travel safety tips.
- **Side-by-Side Elevation Comparison:** Compare any two places with height difference calculations and a bar chart visualization.
- **Ask Geography AI:** Interactive Q&A tab for custom geography, climate, and disaster-risk questions.
- **Curated Quick-Picks:** One-click buttons for nature spots & hill stations (*Munnar, Coorg, Leh, Manali*), pleasant climate cities (*Bengaluru, Ooty, Araku Valley, Shillong*), and regions (*Rayalaseema, Coastal Andhra, Telangana, Malnad*).
- **Integrated FastAPI Architecture:** Runs FastAPI (`127.0.0.1:8000`) in a background daemon thread inside the Streamlit process with a live status indicator pill (`FastAPI Online`).

---

## Project Structure

- `app.py` — Streamlit frontend with custom glassmorphism UI, interactive map, charts, and FastAPI background runner.
- `backend.py` — FastAPI backend exposing `/`, `/geo-info`, and `/ask-llm` endpoints, integrating Open-Meteo, USGS, and Groq LLM.
- `requirements.txt` — Python dependencies (`fastapi`, `uvicorn`, `streamlit`, `requests`, `groq`, `pydantic`, `pandas`).

---

## APIs & Tech Stack

- **Frontend:** Streamlit (custom CSS)
- **Backend:** FastAPI, Uvicorn, Pydantic
- **AI / LLM:** Groq API (auto-selects active chat models)
- **Geospatial & Climate Data:** Open-Meteo Geocoding, Elevation, Forecast & Air Quality APIs
- **Seismic Data:** USGS Earthquake Hazards Program API
- **Data Handling:** Pandas

---

## Run Locally

1. Clone the repository:
   ```bash
   git clone [https://github.com/Nandeesh7989/geo-elevation-ai.git](https://github.com/Nandeesh7989/geo-elevation-ai.git)
   cd geo-elevation-ai
