# Quick Start Guide

## 1. Install Dependencies

```powershell
# Create virtual environment
python -m venv venv

# Activate (PowerShell)
.\venv\Scripts\Activate.ps1

# Install packages
pip install -r requirements.txt
```

## 2. Configure Environment

```powershell
# Copy example env file
Copy-Item .env.example .env

# Edit .env with your actual keys
notepad .env
```

**Required keys:**
- `GOOGLE_MAPS_API_KEY` - Get from [Google Cloud Console](https://console.cloud.google.com/)
- `OPENAI_API_KEY` - Get from [OpenAI Platform](https://platform.openai.com/)

## 3. Run the Application

```powershell
# Start server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open browser: http://localhost:8000

## 4. Test with curl

```powershell
# Text query
curl -X POST http://localhost:8000/api/text-query `
  -H "Content-Type: application/json" `
  -d '{\"text\": \"nearest airport\", \"lat\": 12.9716, \"lng\": 77.5946}'

# Direct places API
curl "http://localhost:8000/api/places/nearest-airport?lat=12.9716&lng=77.5946"
```

## 5. Switch to Ollama (Optional)

```powershell
# Install Ollama from https://ollama.ai/download

# Pull model
ollama pull llama3:8b

# Update .env
# LLM_PROVIDER=ollama
# LLM_MODEL=llama3:8b
```

## Architecture

```
Browser UI (Mic + Text + Continuous GPS Tracking) 
    ↓
FastAPI Backend
    ↓
STT Service (Whisper API / Local)
    ↓
LLM Planner (OpenAI / Anthropic / Ollama)
    ↓
Google Maps APIs (Places + Distance Matrix) + OpenWeather (Current Weather Data)
    ↓
JSON Response with Traffic & Weather Data
```

## Location Tracking

**Browser UI:** Uses `watchPosition()` for continuous GPS tracking
- Automatically updates when device moves
- Shows accuracy indicator: 🎯 (<50m), 📍 (<100m), 📌 (>100m)
- Each query sends current real-time location

**API Requests:** Third-party apps must provide `lat` and `lng` parameters

## File Structure Created

✅ FastAPI app with async endpoints  
✅ Multi-provider LLM routing (OpenAI/Anthropic/Ollama)  
✅ Multi-provider STT (Whisper API/faster-whisper/Vosk)  
✅ Google Maps integration (Places + Distance Matrix)  
✅ Browser UI with microphone recording  
✅ Geolocation API integration  
✅ Pydantic v2 config & validation  
✅ Structured logging  
✅ CORS middleware  
✅ Error handling  
✅ Postman collection  
✅ Complete documentation  

## Testing in Browser

Open http://localhost:8000 and:

1. **Grant Permissions**: Allow microphone and location when prompted
2. **Location Tracking**: Your location updates automatically when you move
   - Hover over location status to see accuracy and last update time
3. **Try Context-Aware Queries**:
   - Voice: Press and hold mic button: "Tell me about Taj Mahal"
   - Text: Type and press Enter: "Find me a Taj Hotel"
   - Voice: "Hotels near Taj Mahal"
   - Text: "What's the weather like?"
   - Voice: "How far is the nearest airport?"

## Next Steps

1. Enable Google Maps APIs in Cloud Console (Places, Distance Matrix)
2. Get OpenWeatherMap API key for weather queries (optional)
3. Add billing to Google Cloud for traffic data
4. Test voice recording in browser (requires mic permissions)
5. Try different LLM models via UI dropdown
6. Deploy to cloud (Azure/AWS/GCP) with HTTPS for geolocation

Enjoy! 🚀
