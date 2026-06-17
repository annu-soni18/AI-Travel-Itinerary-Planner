# Pathwise — AI Travel Planner

Budget-aware AI travel planner built with LangGraph, Groq LLaMA 3.3 70B, real APIs, and DeepEval scoring.

## Stack
- **LangGraph** — stateful 8-node agent with budget validation loop
- **Groq LLaMA 3.3 70B** — itinerary generation + DeepEval judge
- **Amadeus API** — real flight and hotel prices
- **Google Places API** — destination activities
- **OpenWeather API** — travel window forecast
- **DeepEval** — faithfulness, relevancy, budget adherence scoring
- **GCP Cloud Run** — deployment

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
# Fill in your API keys in .env
streamlit run app.py
```

## Deploy to GCP Cloud Run

```bash
gcloud builds submit --tag gcr.io/YOUR_PROJECT/pathwise
gcloud run deploy pathwise \
  --image gcr.io/YOUR_PROJECT/pathwise \
  --platform managed \
  --region asia-south1 \
  --allow-unauthenticated \
  --set-env-vars GROQ_API_KEY=...,AMADEUS_CLIENT_ID=...
```

## Graph nodes
1. `init` — compute day schedule, effective sightseeing days
2. `fetch_transport` — Amadeus flights or RailwayAPI trains
3. `fetch_hotels` — Amadeus hotel offers filtered by budget tier
4. `fetch_weather` — OpenWeather 5-day forecast
5. `fetch_activities` — Google Places nearby search
6. `estimate_costs` — sum all categories
7. `validate_budget` — loop back if over budget (max 3 replans)
8. `generate` — Groq LLaMA structured JSON itinerary
9. `run_evals` — DeepEval scoring (faithfulness, relevancy, budget adherence)
