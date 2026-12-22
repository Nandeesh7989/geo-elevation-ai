# 🌍 GeoPulse

**Real-Time Elevation, Climate & Seismic Intelligence**

GeoPulse is a full-stack geospatial intelligence and disaster-risk dashboard built with **FastAPI**, **Streamlit**, **Groq LLM**, **Open-Meteo APIs**, and the **USGS Earthquake API**. It combines real-time coordinates, sea-level elevation, live weather, air quality (AQI), and 5-year historical seismic activity with AI-generated terrain and disaster-risk assessments.

## Live App
Click here to open the app: [Open GeoPulse](https://geo-elevation-ai-7bujucztdbddkzvy37zwzt.streamlit.app/)

*(Both the Streamlit frontend and the FastAPI backend run together in a single deployment on Streamlit Community Cloud.)*

---

## Key Features

- **Location & Elevation Lookup:** Fetches latitude, longitude, and exact sea-level elevation (in meters and feet) via Open-Meteo Geocoding and Elevation APIs, with automatic fallback handling to stay resilient against rate limits.
- **Altitude Tier Classification:** Automatically categorizes locations into *Coastal / Lowland*, *Plains / Plateau Base*, *Upland / Mild Hills*, *Hill Station*, or *High Altitude / Alpine*.
- **Live Weather & Air Quality (AQI):** Displays current temperature, relative humidity, wind speed, and US AQI rating using Open-Meteo Forecast and Air Quality APIs.
- **5-Year Seismic History:** Queries the **USGS Earthquake API** for recorded earthquakes (`M >= 2.5`) within a 250 km radius over the past 5 years, showing event count, maximum magnitude, depth, date, and location.
- **AI Terrain & Disaster Risk Assessment:** Uses **Groq LLM** (with automatic active chat-model detection) to analyze elevation, weather, and seismic history and generate a structured risk assessment (*Low / Moderate / High*) covering flood/cyclone, landslide, heatwave, and seismic risks alongside travel safety tips.
- **Side-by-Side Elevation Comparison:** Compare any two locations with elevation difference calculations and a bar chart visualization.
- **Ask Geography AI:** Interactive Q&A tab for custom geography, climate, and disaster-risk questions.
- **Curated Quick-Picks:** One-click buttons for nature spots & hill stations (*Munnar, Coorg, Leh, Manali*), pleasant climate cities (*Bengaluru, Ooty, Araku Valley, Shillong*), and regions (*Rayalaseema, Coastal Andhra, Telangana, Malnad*).
- **Integrated FastAPI Architecture:** Runs FastAPI (`127.0.0.1:8000`) in a background daemon thread inside the Streamlit process with a live pulsing status indicator pill (`FastAPI Online`).

---

## Project Structure

- `app.py` — Streamlit frontend featuring custom glassmorphism UI, gradient hero branding, interactive map, charts, and background FastAPI runner.
- `backend.py` — FastAPI backend exposing `/`, `/geo-info`, and `/ask-llm` endpoints, integrating Open-Meteo, USGS, place-name aliases, and Groq LLM.
- `requirements.txt` — Python dependencies (`fastapi`, `uvicorn`, `streamlit`, `requests`, `groq`, `pydantic`, `pandas`).

---

## Tech Stack & APIs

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
