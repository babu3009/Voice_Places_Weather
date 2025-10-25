# Voice Places Weather - Location Intelligence with Voice Input

A production-ready Python 3.11 application that combines voice input, LLM intent parsing, and Google Places/Maps APIs to answer location-based queries with real-time traffic data.

## Motivation

This project exists to make voice-first, on-the-go queries safer and more reliable. When you’re driving or walking, you can’t afford wrong directions or noisy screens—hands-free accuracy builds user trust and keeps people focused. Our mobile experience (LiveKit voice agents + GPT-4o-mini for NLU/agent routing) needs a backend that consistently returns the right place, every time.

What’s broken today:
- Intent vs. entity mismatch: “Locate nearby airport” returning an airport taxi stand.
- Category conflation: “Where is Taj Mahal” surfacing a hotel named “Taj Mahal.”
- Nearest vs. relevant: “How far is the nearest metro station” not actually returning the closest.

This repo’s goal: provide a robust POI pipeline and API layer that the mobile client can consume to validate fixes and unblock shipping. It focuses on correctness, clarity, and repeatability.

Approach (high level):
- Intent + entity parsing with guardrails.
- Category normalization (airport ≠ taxi stand; landmark ≠ hotel).
- Distance-aware ranking for “nearest.”
- Re-query/confirm loop on ambiguous results.
- Clean REST endpoints with versioning and telemetry.

POC scope:
- Sample prompts and a small test harness.
- Reference API with OpenAPI spec.
- Fallback heuristics when APIs are noisy.
- Eval scripts for regression testing.

Expected outcomes & success criteria:
- ≥90% precision@1 on a representative POI test set.
- “Nearest” within a tight tolerance (e.g., ≤200m or ≤10% of optimal).
- Integration-ready endpoints and clear, structured logs/telemetry.

Why now: we’re preparing for launch and need to restore user trust with a voice experience that’s accurate, hands-free, and dependable.

## Features

- 🎤 **Voice Input**: Record audio via browser microphone, transcribe to text
- 🤖 **Multi-LLM Support**: Switch between OpenAI, Anthropic Claude, or local Ollama models
- 🗣️ **Flexible STT**: OpenAI Whisper API or local `faster-whisper`
- 🗺️ **Google Maps Integration**: Places API + Distance Matrix with live traffic
- 🌤️ **Weather Integration**: OpenWeatherMap API with smart location resolution
- 🏛️ **Context-Aware Places**: LLM distinguishes landmarks vs hotels (e.g., "Taj Mahal" vs "Taj Hotel")
- 🏨 **Hotel Search**: Find hotels with ratings, reviews, availability, and booking links
- 📍 **Continuous Location Tracking**: Browser UI automatically updates location when device moves
- 🚀 **FastAPI Backend**: Async, typed, RESTful API
- 💻 **Browser UI**: Single-page app with geolocation, mic recording, and results visualization
- 🔄 **Runtime Switching**: Change LLM/STT providers via environment variables
- ⚙️ **Detailed Configuration**: See [CONFIGURATION.md](docs/CONFIGURATION.md) for all options.

## Use Cases

1. **"Locate the nearby airport"** → Finds nearest domestic/international airport from your location
2. **"How far is the nearest metro station?"** → Returns nearest by distance AND best by travel time (considering traffic)
3. **"What's the weather like?"** → Returns current weather at your location with temperature, humidity, wind, etc.
4. **"Tell me about Taj Mahal"** → LLM recognizes landmark intent, returns monument info with ratings, reviews, photos
5. **"Find me a Taj Hotel"** → LLM distinguishes hotel vs landmark, returns hotel details with availability and reviews
6. **"Hotels near Taj Mahal"** → Smart context: finds hotels near the monument, not the hotel chain

## Prerequisites

- Python 3.11+
- Google Maps API key with these APIs enabled:
  - Places API (New)
  - Distance Matrix API
  - (Optional) Geolocation API for IP-based fallback
- API keys for your chosen LLM provider:
  - OpenAI API key, OR
  - Anthropic API key, OR
  - Local Ollama instance running
- (Optional) OpenWeatherMap API key for weather queries:
  - Get free key at https://openweathermap.org/api

## Quick Start

### 1. Clone and Setup

```bash
cd c:\Code\python\cara-poc
python -m venv venv
.\venv\Scripts\Activate.ps1  # Windows PowerShell
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env with your API keys
```

**Required settings:**
- `GOOGLE_MAPS_API_KEY`: Your Google Cloud API key
- `OPENAI_API_KEY` or `ANTHROPIC_API_KEY`: Depending on LLM_PROVIDER
- `LLM_PROVIDER`: One of `openai`, `anthropic`, `ollama`
- `STT_PROVIDER`: One of `openai_whisper_api`, `faster_whisper_local`, `vosk_local`
- `OPENWEATHER_API_KEY`: (Optional) For weather queries

### 3. Get API Keys

**Google Maps API Key:**
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing
3. Enable these APIs:
  - Places API (New)
  - Distance Matrix API
4. Create credentials → API key
5. Restrict key (recommended):
   - API restrictions: Select only enabled APIs
   - Application restrictions: HTTP referrers (for production)

**OpenWeatherMap API Key (Optional):**
1. Go to [OpenWeatherMap](https://openweathermap.org/api)
2. Sign up for free account
3. Use the "Current Weather Data" API for current conditions (no One Call subscription required)
4. Copy API key from account dashboard

### 4. Run the Application

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Visit: http://localhost:8000

## Using Ollama (Local LLM)

1. Install Ollama: https://ollama.ai/download
2. Pull a model:
   ```bash
   ollama pull llama3:8b
   # or
   ollama pull phi3
   ```
3. Update `.env`:
   ```
   LLM_PROVIDER=ollama
   LLM_MODEL=llama3:8b
   OLLAMA_BASE_URL=http://localhost:11434
   ```

## Using Local STT

### faster-whisper (Recommended for local)

```bash
pip install faster-whisper
```

Update `.env`:
```
STT_PROVIDER=faster_whisper_local
STT_MODEL=base
```

Models: `tiny`, `base`, `small`, `medium`, `large-v2`

### Vosk

```bash
pip install vosk
# Download model from https://alphacephei.com/vosk/models
# Extract to ./models/vosk-model-en-us-0.22
```

Update `.env`:
```
STT_PROVIDER=vosk_local
STT_MODEL=./models/vosk-model-en-us-0.22
```

## API Examples

### Voice Query

```bash
curl -F "file=@recording.webm" -F "lat=12.9716" -F "lng=77.5946" \
  http://localhost:8000/api/voice-query
```

### Text Query

```bash
curl -X POST http://localhost:8000/api/text-query \
  -H "Content-Type: application/json" \
  -d '{
    "text": "What is the nearest airport?",
    "lat": 12.9716,
    "lng": 77.5946
  }'
```

### Direct Places API

```bash
# Nearest airport
curl "http://localhost:8000/api/places/nearest-airport?lat=12.9716&lng=77.5946"

# Metro options (distance vs time)
curl "http://localhost:8000/api/places/metro-options?lat=12.9716&lng=77.5946"

# Current weather
curl "http://localhost:8000/api/weather/current?lat=12.9716&lng=77.5946"

# Weather by location name
curl "http://localhost:8000/api/weather/current?location=Tokyo"
```

## API Response Format

```json
{
  "text": "What is the nearest airport?",
  "intent": "nearest_airport",
  "data": {
    "primary": {
      "name": "Kempegowda International Airport",
      "place_id": "ChIJ...",
      "lat": 13.1986,
      "lng": 77.7066,
      "distance_m": 35420,
      "drive_time_sec": 2640,
      "maps_url": "https://www.google.com/maps/dir/?api=1&destination=13.1986,77.7066"
    },
    "alternatives": [...]
  },
  "reasoning": "Found 3 airports within 50km. Kempegowda is nearest by both distance and drive time."
}
```

## Runtime Provider Override

You can override LLM provider/model per request via headers:

```bash
curl -X POST http://localhost:8000/api/text-query \
  -H "Content-Type: application/json" \
  -H "X-LLM-Provider: anthropic" \
  -H "X-LLM-Model: claude-3-5-sonnet-20241022" \
  -d '{"text": "nearest metro", "lat": 12.97, "lng": 77.59}'
```

## Project Structure

```
cara-poc/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI app factory
│   ├── config.py            # Pydantic settings
│   ├── deps.py              # Dependency injection
│   ├── routers/
│   │   ├── ui.py            # UI routes
│   │   ├── voice.py         # Voice query endpoint
│   │   ├── text.py          # Text query endpoint
│   │   └── places.py        # Direct Places API endpoints
│   ├── services/
│   │   ├── llm/
│   │   │   ├── base.py      # LLM protocol
│   │   │   ├── planner.py   # Intent parsing
│   │   │   ├── openai_client.py
│   │   │   ├── anthropic_client.py
│   │   │   └── ollama_client.py
│   │   ├── stt/
│   │   │   ├── base.py      # STT protocol
│   │   │   ├── openai_whisper.py
│   │   │   ├── faster_whisper.py
│   │   │   └── vosk_client.py
│   │   └── google/
│   │       ├── maps_client.py    # API wrapper
│   │       └── logic.py          # Business logic
│   ├── templates/
│   │   └── index.html       # UI
│   └── static/
│       ├── app.js           # Frontend logic
│       └── app.css          # Styles
├── examples/
│   └── postman_collection.json
├── pyproject.toml
├── requirements.txt
├── .env.example
└── README.md
```

## Traffic-Aware Travel Times

The Distance Matrix API provides real-time traffic estimates when:
- `departure_time=now`
- `traffic_model=best_guess`
- Mode is `driving`
- Billing is enabled on your Google Cloud project

For metro/transit queries, the app compares:
1. **Nearest by distance**: Straight-line + driving time
2. **Best by travel time**: May be slightly farther but faster due to traffic/route

## Security Notes

- **API Keys**: Never commit `.env` to version control
- **CORS**: Configure `CORS_ORIGINS` for production domains
- **Rate Limiting**: Implement using libraries like `slowapi` (documented but not included by default)
- **Audio Size**: Limited to `MAX_AUDIO_SIZE_MB` (default 25MB)
- **Geolocation Privacy**: Audio and location data are not stored; processed in-memory only

## Error Handling

- `400`: Invalid request (missing params, bad JSON)
- `413`: Audio file too large
- `422`: Validation error (Pydantic)
- `500`: Internal server error (check logs for API failures)
- `503`: Service unavailable (LLM/STT/Maps API unreachable)

## Logging

Structured JSON logs written to stdout. In production, pipe to logging service:

```bash
uvicorn app.main:app --log-config logging.json
```

## Testing

Example test queries:
- "Where is the nearest airport?"
- "How far is the closest metro station?"
- "Find me a gas station nearby"
- "What's the best route to the train station considering traffic?"

## Browser Compatibility

- **Geolocation API**: Chrome, Firefox, Safari, Edge (requires HTTPS in production)
- **MediaRecorder**: Chrome, Firefox, Safari 14.1+, Edge
- **Audio Format**: WebM (Opus) primary, falls back to WAV

## Postman Collection

Import `examples/postman_collection.json` for pre-configured API requests.

## Troubleshooting

**"Google Maps API error: REQUEST_DENIED"**
- Check API key validity
- Ensure APIs are enabled in Google Cloud Console
- Verify billing is enabled for Distance Matrix traffic data

**"STT transcription failed"**
- For OpenAI Whisper: Check API key and quota
- For local models: Ensure models are downloaded and paths are correct

**"LLM returned invalid JSON"**
- Try different model (e.g., `gpt-4` instead of `gpt-3.5-turbo`)
- Check `services/llm/planner.py` system prompt

**"Weather service not configured"**
- Add `OPENWEATHER_API_KEY` to `.env` file
- Ensure your OpenWeather API key is active (Current Weather Data)
- Wait a few minutes after creating key for activation

**"Microphone not working"**
- Enable microphone permissions in browser
- Use HTTPS (required for getUserMedia in production)
- Check browser console for errors

**"Location not updating"**
- Ensure location permissions are granted in browser
- Check browser console for geolocation errors
- Use HTTPS in production (some browsers require it)
- High accuracy GPS may take a few seconds to acquire
- Location accuracy shown in status (hover for details)

## License

MIT

## Contributing

Pull requests welcome! Please ensure code is typed, formatted (black/ruff), and includes docstrings.

---

**Built with FastAPI, OpenAI/Anthropic/Ollama, Google Maps Platform, and modern web APIs.**
