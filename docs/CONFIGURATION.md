# Configuration Guide

This guide explains all configuration options available in the `.env` file.

## Quick Setup

1. Copy the example file:
   ```bash
   cp .env.example .env
   ```

2. Edit `.env` with your API keys and preferences

3. Restart the application for changes to take effect

## LLM Configuration

### LLM_PROVIDER

**Description**: Choose which LLM service to use for intent classification and planning.

**Options**:
- `openai` - OpenAI GPT models (requires OPENAI_API_KEY)
- `anthropic` - Anthropic Claude models (requires ANTHROPIC_API_KEY)
- `ollama` - Local Ollama models (requires Ollama running locally)

**Example**:
```env
LLM_PROVIDER=anthropic
```

### LLM_MODEL

**Description**: Specify the exact model name for your chosen provider.

**OpenAI Models**:
- `gpt-4o` - Latest GPT-4 Omni (most capable, higher cost)
- `gpt-4o-mini` - Faster, cheaper GPT-4 variant (recommended)
- `gpt-4-turbo` - GPT-4 Turbo with 128K context
- `gpt-3.5-turbo` - Fast and affordable (good for testing)

**Anthropic Models**:
- `claude-3-5-sonnet-20241022` - Latest Claude 3.5 Sonnet (recommended)
- `claude-3-opus-20240229` - Most capable, highest cost
- `claude-3-sonnet-20240229` - Balanced performance
- `claude-3-haiku-20240307` - Fastest, most affordable

**Ollama Models**:
- `llama2` - Meta's Llama 2
- `mistral` - Mistral 7B
- `codellama` - Code-focused Llama
- Any model you've pulled locally with `ollama pull <model>`

**Examples**:
```env
# Use OpenAI with GPT-4 Mini
LLM_PROVIDER=openai
LLM_MODEL=gpt-4o-mini

# Use Anthropic with Claude 3.5 Sonnet
LLM_PROVIDER=anthropic
LLM_MODEL=claude-3-5-sonnet-20241022

# Use local Ollama with Mistral
LLM_PROVIDER=ollama
LLM_MODEL=mistral
```

### API Keys

**OPENAI_API_KEY**:
- Required if `LLM_PROVIDER=openai` or `STT_PROVIDER=openai_whisper_api`
- Get from: https://platform.openai.com/api-keys
- Format: `sk-proj-...`

**ANTHROPIC_API_KEY**:
- Required if `LLM_PROVIDER=anthropic`
- Get from: https://console.anthropic.com/settings/keys
- Format: `sk-ant-...`

**OLLAMA_BASE_URL**:
- Required if `LLM_PROVIDER=ollama`
- Default: `http://localhost:11434`
- Change if Ollama runs on different host/port

**Example**:
```env
OPENAI_API_KEY=sk-proj-abcdef123456...
ANTHROPIC_API_KEY=sk-ant-xyz789...
OLLAMA_BASE_URL=http://localhost:11434
```

## Speech-to-Text Configuration

### STT_PROVIDER

**Description**: Choose which speech-to-text service to use for voice transcription.

**Options**:
- `openai_whisper_api` - OpenAI's cloud Whisper API (requires OPENAI_API_KEY)
- `faster_whisper_local` - Local faster-whisper (no API key needed, runs offline)

**Comparison**:

| Feature | openai_whisper_api | faster_whisper_local |
|---------|-------------------|---------------------|
| **Cost** | Pay per minute | Free (local) |
| **Quality** | Excellent | Excellent (same model) |
| **Speed** | Fast (cloud) | Medium (depends on CPU) |
| **Privacy** | Audio sent to OpenAI | Fully local |
| **Setup** | Just API key | Download model (~140MB-3GB) |
| **Internet** | Required | Not required |

**Example**:
```env
# Use cloud Whisper API
STT_PROVIDER=openai_whisper_api

# Use local faster-whisper
STT_PROVIDER=faster_whisper_local
```

### STT_MODEL

**Description**: Model name for your chosen STT provider.

**For openai_whisper_api**:
- `whisper-1` - Only available option (OpenAI's production Whisper)

**For faster_whisper_local**:
- `tiny` - Fastest, ~39M params, ~75MB, least accurate
- `base` - Fast, ~74M params, ~142MB, good for testing
- `small` - Balanced, ~244M params, ~466MB (recommended for most users)
- `medium` - Better accuracy, ~769M params, ~1.5GB
- `large-v2` - High accuracy, ~1550M params, ~3GB
- `large-v3` - Latest large model, ~1550M params, ~3GB (best quality)

**Examples**:
```env
# Cloud Whisper
STT_PROVIDER=openai_whisper_api
STT_MODEL=whisper-1

# Local small model (good balance)
STT_PROVIDER=faster_whisper_local
STT_MODEL=small

# Local large-v3 (best quality, slowest)
STT_PROVIDER=faster_whisper_local
STT_MODEL=large-v3
```

### Model Download

When using `faster_whisper_local`, the model downloads automatically on first use:
- Models stored in: `~/.cache/huggingface/hub/`
- First transcription will be slower (downloading model)
- Subsequent uses are fast (model cached locally)

**Recommended by hardware**:
- **Weak CPU**: `tiny` or `base`
- **Average CPU**: `small` (best balance)
- **Strong CPU**: `medium` or `large-v3`
- **GPU available**: `large-v3` with compute_type="float16"

## Google Maps Configuration

### GOOGLE_MAPS_API_KEY

**Description**: Google Maps Platform API key for location services.

**Required APIs**:
- Places API (Text Search)
- Place Details API
- Nearby Search API
- Distance Matrix API
  

**Get your key**:
1. Go to: https://console.cloud.google.com/
2. Create a project
3. Enable required APIs
4. Create credentials → API key
5. Restrict key (recommended)

**Example**:
```env
GOOGLE_MAPS_API_KEY=AIzaSyABC123...
```

### DEFAULT_LAT / DEFAULT_LNG

**Description**: Default coordinates when user location unavailable.

**Example**:
```env
# Bangalore, India
DEFAULT_LAT=12.9716
DEFAULT_LNG=77.5946

# New York City, USA
DEFAULT_LAT=40.7128
DEFAULT_LNG=-74.0060
```

## Weather Configuration

### OPENWEATHER_API_KEY

**Description**: OpenWeatherMap API key for weather queries (optional feature).

**Get your key**:
1. Go to: https://openweathermap.org/api
2. Sign up for free account
3. Use the "Current Weather Data" API for current weather and the Geocoding API (geo/1.0/direct) for resolving place names
4. Copy API key from dashboard

**Example**:
```env
OPENWEATHER_API_KEY=abc123def456...
```

**If not configured**: Weather queries will return an error message.

## Application Settings

### APP_NAME

**Description**: Application name (mainly for logging).

**Default**: `voice-places`

### DEBUG

**Description**: Enable debug mode for detailed logging.

**Options**:
- `true` - Verbose logging, stack traces, auto-reload
- `false` - Production logging only

**Example**:
```env
DEBUG=false
```

### CORS_ORIGINS

**Description**: Allowed CORS origins (comma-separated).

**Example**:
```env
CORS_ORIGINS=http://localhost:8000,http://127.0.0.1:8000,https://yourdomain.com
```

### MAX_AUDIO_SIZE_MB

**Description**: Maximum audio file size for uploads.

**Default**: `25` (MB)

**Example**:
```env
MAX_AUDIO_SIZE_MB=50
```

## Complete Configuration Examples

### Example 1: Cloud-based (OpenAI Everything)

```env
# Application
APP_NAME=voice-places
DEBUG=true
CORS_ORIGINS=http://localhost:8000

# LLM: OpenAI GPT-4o-mini
LLM_PROVIDER=openai
LLM_MODEL=gpt-4o-mini
OPENAI_API_KEY=sk-proj-abc123...

# STT: OpenAI Whisper API
STT_PROVIDER=openai_whisper_api
STT_MODEL=whisper-1

# Google Maps
GOOGLE_MAPS_API_KEY=AIzaSyABC123...
DEFAULT_LAT=12.9716
DEFAULT_LNG=77.5946

# Weather
OPENWEATHER_API_KEY=abc123...

# Limits
MAX_AUDIO_SIZE_MB=25
```

### Example 2: Anthropic LLM + Local Whisper

```env
# Application
APP_NAME=voice-places
DEBUG=false
CORS_ORIGINS=http://localhost:8000

# LLM: Anthropic Claude 3.5 Sonnet
LLM_PROVIDER=anthropic
LLM_MODEL=claude-3-5-sonnet-20241022
ANTHROPIC_API_KEY=sk-ant-xyz789...

# STT: Local faster-whisper
STT_PROVIDER=faster_whisper_local
STT_MODEL=small

# Google Maps
GOOGLE_MAPS_API_KEY=AIzaSyABC123...
DEFAULT_LAT=40.7128
DEFAULT_LNG=-74.0060

# Weather
OPENWEATHER_API_KEY=abc123...

# Limits
MAX_AUDIO_SIZE_MB=25
```

### Example 3: Fully Local (Ollama + faster-whisper)

```env
# Application
APP_NAME=voice-places
DEBUG=true
CORS_ORIGINS=http://localhost:8000

# LLM: Local Ollama with Mistral
LLM_PROVIDER=ollama
LLM_MODEL=mistral
OLLAMA_BASE_URL=http://localhost:11434

# STT: Local faster-whisper
STT_PROVIDER=faster_whisper_local
STT_MODEL=base

# Google Maps (still required for location services)
GOOGLE_MAPS_API_KEY=AIzaSyABC123...
DEFAULT_LAT=12.9716
DEFAULT_LNG=77.5946

# Weather (optional)
OPENWEATHER_API_KEY=

# Limits
MAX_AUDIO_SIZE_MB=25
```

### Example 4: Production (Anthropic + Cloud Whisper)

```env
# Application
APP_NAME=voice-places-prod
DEBUG=false
CORS_ORIGINS=https://app.example.com,https://www.example.com

# LLM: Anthropic Claude 3 Opus (most capable)
LLM_PROVIDER=anthropic
LLM_MODEL=claude-3-opus-20240229
ANTHROPIC_API_KEY=sk-ant-prod-key...

# STT: OpenAI Whisper API
STT_PROVIDER=openai_whisper_api
STT_MODEL=whisper-1
OPENAI_API_KEY=sk-proj-prod-key...

# Google Maps
GOOGLE_MAPS_API_KEY=AIzaSyAProdKey...
DEFAULT_LAT=37.7749
DEFAULT_LNG=-122.4194

# Weather
OPENWEATHER_API_KEY=prodkey123...

# Limits
MAX_AUDIO_SIZE_MB=10
```

## Runtime Override via Headers

You can override LLM provider/model per request using HTTP headers:

```bash
curl -X POST "http://localhost:8000/api/text-query" \
  -H "Content-Type: application/json" \
  -H "X-LLM-Provider: anthropic" \
  -H "X-LLM-Model: claude-3-5-sonnet-20241022" \
  -d '{"text": "Where is the nearest airport?"}'
```

**Available headers**:
- `X-LLM-Provider`: Override LLM provider
- `X-LLM-Model`: Override LLM model

## Troubleshooting

### "OpenAI API key not configured"
- Ensure `OPENAI_API_KEY` is set in `.env`
- Check the key starts with `sk-proj-` or `sk-`
- Verify the key is valid at https://platform.openai.com/api-keys

### "Anthropic API key not configured"
- Ensure `ANTHROPIC_API_KEY` is set in `.env`
- Check the key starts with `sk-ant-`
- Verify at https://console.anthropic.com/

### "faster-whisper not installed"
- Install: `pip install faster-whisper`
- Requires: `ffmpeg` (install with `apt install ffmpeg` or `brew install ffmpeg`)

### "Unknown LLM provider"
- Check `LLM_PROVIDER` is one of: `openai`, `anthropic`, `ollama`
- Ensure no typos or extra spaces

### Ollama connection failed
- Ensure Ollama is running: `ollama serve`
- Check URL: `OLLAMA_BASE_URL=http://localhost:11434`
- Verify model exists: `ollama list`
- Pull model if needed: `ollama pull mistral`

### Model downloads slowly (faster-whisper)
- First use downloads model from Hugging Face
- Check internet connection
- Models cached after first download
- Consider starting with `tiny` or `base` for testing

## Best Practices

✅ **Use environment variables** - Never commit API keys to git  
✅ **Test locally first** - Use cheaper models during development  
✅ **Monitor costs** - Track API usage for OpenAI/Anthropic  
✅ **Consider local options** - faster-whisper and Ollama are free  
✅ **Restrict API keys** - Use Google Cloud/OpenAI restrictions  
✅ **Use appropriate models** - Balance cost, speed, and quality  

## Cost Optimization

**Lowest cost setup** (only Google Maps required):
```env
LLM_PROVIDER=ollama
LLM_MODEL=mistral
STT_PROVIDER=faster_whisper_local
STT_MODEL=small
```

**Balanced setup** (good quality, moderate cost):
```env
LLM_PROVIDER=openai
LLM_MODEL=gpt-4o-mini
STT_PROVIDER=openai_whisper_api
STT_MODEL=whisper-1
```

**Best quality setup** (highest cost):
```env
LLM_PROVIDER=anthropic
LLM_MODEL=claude-3-opus-20240229
STT_PROVIDER=openai_whisper_api
STT_MODEL=whisper-1
```

## Summary

The configuration system provides:
- ✅ Explicit provider selection (no ambiguity)
- ✅ Model name customization per provider
- ✅ Cloud and local options for both LLM and STT
- ✅ Runtime override capability via headers
- ✅ Clear documentation with examples
- ✅ Flexible setup from fully local to fully cloud

Choose the configuration that best fits your needs, budget, and privacy requirements!
