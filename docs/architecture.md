# Architecture

This document describes the end-to-end architecture of the CARA PoC application: components, request flows, external services, and key implementation files.

## Overview

- Frontend: Vanilla JS + Tailwind in `app/templates/index.html` and `app/static/app.js`
- Backend: FastAPI app with routers in `app/routers/` and services/clients in `app/services/`
- LLM: Planner to classify user intent; Responder to craft concise assistant replies
- Maps/Places: Google Places API (New) v1 with resilient fallback on 403
- Weather: OpenWeather geocoding (direct + reverse) and Current Weather Data (`2.5/weather`)
- Voice: STT via OpenAI Whisper or local Faster-Whisper; TTS via browser Web Speech API with persona and gender options
- Tests: `pytest` + `respx` suite in `tests/`

## High-level diagram

```mermaid
graph TD
  U[User] -->|Voice/Text| FE[Frontend (index.html, app.js)]
  FE -->|Text/Voice query + lat/lng + settings| BE[FastAPI Backend]
  BE -->|Classify intent| LLMPlanner[PlannerService (LLM)]
  LLMPlanner -->|Intent + params| BE
  BE -->|Domain call| Svc[Domain Services]
  Svc -->|Weather| OWM[(OpenWeather)]
  Svc -->|Places| GMaps[(Google Places (New) v1)]
  BE -->|Compose result| LLMResponder[ResponderService (LLM)]
  LLMResponder -->|assistant_message| BE
  BE -->|JSON {result, assistant_message}| FE
  FE -->|Optional speak| TTS[Web Speech API]
```

Rendered image exports (kept in sync with the Mermaid source above):

![High-level architecture (SVG)](./assets/high-level.svg)

![High-level architecture (PNG)](./assets/high-level.png)

## Core request flows

### 1) Weather (text or voice) using current device location

```mermaid
sequenceDiagram
  participant U as User
  participant FE as Frontend (app.js)
  participant BE as FastAPI (text/voice routers)
  participant Plan as PlannerService (LLM)
  participant W as WeatherClient (OpenWeather)
  participant Resp as ResponderService (LLM)
  participant TTS as Web Speech API

  U->>FE: "What's the weather here?"
  FE->>FE: Geolocation watchPosition → lat/lng
  FE->>BE: POST /text (or /voice) with user_text, lat/lng, persona, LLM headers
  BE->>Plan: Classify intent (always injects lat/lng)
  Plan-->>BE: {intent: weather_query|weather, params, notes}
  BE->>BE: Detect current-location phrases → skip geocode
  BE->>W: get_weather(lat,lng, units)
  W-->>BE: Current weather (2.5/weather)
  BE->>W: reverse_geocode(lat,lng) for display name
  W-->>BE: Friendly place name
  BE->>Resp: Generate assistant_message (persona aware)
  Resp-->>BE: Short reply string
  BE-->>FE: {result, assistant_message}
  FE->>TTS: Speak assistant_message (if enabled)
```

Rendered image exports:

![Weather flow (SVG)](./assets/flow-weather.svg)

![Weather flow (PNG)](./assets/flow-weather.png)

Notes:
- Uses OpenWeather Current Weather Data (`/data/2.5/weather`) and reverse geocoding (`/geo/1.0/reverse`).
- Phrases like “here / near me / current location” are not geocoded — lat/lng from device are used directly.

### 2) Context-aware places with 403 fallback (Nearby → Text Search)

```mermaid
sequenceDiagram
  participant U as User
  participant FE as Frontend
  participant BE as FastAPI (places route)
  participant Plan as PlannerService
  participant S as PlacesService
  participant G as Google Places (New) v1

  U->>FE: "Find a Taj Hotel near the Taj Mahal"
  FE->>BE: POST /text with user_text, lat/lng
  BE->>Plan: Parse intent
  Plan-->>BE: {intent: hotel_search, params}
  BE->>S: Nearby search (bias to lat/lng or landmark)
  S->>G: places/nearby
  G-->>S: 403 Forbidden (e.g., quota or access)
  S->>G: Fallback to places/textsearch with location bias & distance sort
  G-->>S: Results
  S-->>BE: Normalized place list
  BE-->>FE: JSON result
```

Rendered image exports:

![Places fallback flow (SVG)](./assets/flow-places.svg)

![Places fallback flow (PNG)](./assets/flow-places.png)

Notes:
- Distinguishes landmarks vs hotels based on prompt rules and context.
- Fallback ensures continuity under common 403 cases.

### 3) Voice pipeline (STT → LLM → Domain → TTS)

```mermaid
sequenceDiagram
  participant U as User (Mic)
  participant FE as Frontend (MediaRecorder)
  participant BE as FastAPI (voice)
  participant STT as STT (OpenAI Whisper / Faster-Whisper)
  participant Plan as PlannerService
  participant Dom as Domain Services (Weather/Places)
  participant Resp as ResponderService
  participant TTS as Web Speech API

  U->>FE: Speech input
  FE->>BE: Audio blob
  BE->>STT: Transcribe audio
  STT-->>BE: user_text
  BE->>Plan: Parse intent (with lat/lng)
  Plan-->>BE: intent + params
  BE->>Dom: Weather/Places call(s)
  Dom-->>BE: Results
  BE->>Resp: assistant_message (persona style)
  Resp-->>BE: Text reply
  BE-->>FE: {result, assistant_message}
  FE->>TTS: Speak assistant_message using selected gender/persona
```

Rendered image exports:

![Voice pipeline (SVG)](./assets/flow-voice.svg)

![Voice pipeline (PNG)](./assets/flow-voice.png)

## Components and key files

Backend (FastAPI):
- Routers
  - `app/routers/text.py` — Text query endpoint; sends persona and LLM headers; current-location handling
  - `app/routers/voice.py` — Voice endpoint; STT → planner → domain → responder
  - `app/routers/weather.py` — Direct weather route; reverse geocoding enrichment
- LLM
  - `app/services/llm/planner.py` — Intent classification with strict JSON schema; always injects lat/lng; avoids setting `location_name` to “here/near me/current location”
  - `app/services/llm/responder.py` — Converts structured results into a concise assistant_message with persona styles
- Weather
  - `app/services/weather/weather_client.py` — `geocode_location`, `get_weather`, `reverse_geocode` using OpenWeather
- Places
  - `app/services/places/...` — Google Places (New) v1 clients and service; Nearby with 403 fallback to Text Search; Distance Matrix for drive time
- Utils
  - `app/utils/location_phrases.py` — Detects current-location phrases

Frontend:
- `app/templates/index.html` — UI with Advanced Settings: LLM provider/model, assistant persona, TTS toggle, voice gender
- `app/static/app.js` — Geolocation watchPosition; request/response rendering; TTS selection by persona and gender; weather UI shows display name with small coordinate label

## Data contracts

- Planner output (Pydantic `IntentPlan`):
  - `intent`: one of `nearest_airport | metro_advice | weather_query | weather | landmark_info | hotel_search | chit_chat | unknown`
  - `params`: includes `lat`, `lng`, optional `transport_mode`, `location_name`, `place_name`, `query_type`
  - `notes`: brief reasoning
- API responses from backend include both structured `result` and an `assistant_message` string for TTS.

## Error handling and resilience

- Places 403 fallback: Nearby → Text Search with location bias and distance ordering
- Current-location phrases: skip geocoding, rely on device lat/lng
- Reverse geocoding: enrich display names for coordinate-only weather queries
- Strict planner schema: robust JSON extraction and validation; safe fallback to `unknown` intent

## Configuration

See `docs/CONFIGURATION.md` for environment variables, API keys, and provider options. Highlights:
- OpenWeather API key for geocoding + current weather
- Google Places (New) v1 API key; optional Distance Matrix
- STT: OpenAI Whisper API or local Faster-Whisper (requires ffmpeg)
- LLM provider and model (OpenAI/Anthropic/Ollama)

## Testing

- `pytest` suite with `respx` for HTTP mocking covers:
  - Planner prompt shaping and intent parsing
  - Places service (including 403 fallback)
  - Weather client (geocode, current weather, reverse geocode) and mapping
  - Location phrase helper
  - Router happy paths

## Future enhancements

- Voice preview and explicit voice picker; persist persona/voice selections in `localStorage`
- CI pipeline to run tests and coverage on PRs
- Architecture page images export (optional) and deeper docs per service
