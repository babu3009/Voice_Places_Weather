// Voice Places - Frontend JavaScript

// State
let userLocation = null;
let locationWatchId = null;
let mediaRecorder = null;
let audioChunks = [];
let isRecording = false;

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
    initGeolocation();
    initMicrophone();
    loadProviderStatus();
    initTextHandlers();
    initSpeech();
});

// Clean up location tracking on page unload
window.addEventListener('beforeunload', () => {
    stopGeolocation();
});

// Geolocation with continuous tracking
function initGeolocation() {
    if (!navigator.geolocation) {
        updateLocationStatus('❌ Geolocation not supported');
        return;
    }

    updateLocationStatus('📍 Acquiring location...');

    // Success callback for location updates
    const onLocationSuccess = (position) => {
        const newLat = position.coords.latitude;
        const newLng = position.coords.longitude;
        const accuracy = position.coords.accuracy;
        const timestamp = new Date(position.timestamp);

        // Update global location
        userLocation = {
            lat: newLat,
            lng: newLng,
            accuracy: accuracy,
            timestamp: timestamp
        };

        // Update UI with accuracy indicator
        const accuracyIcon = accuracy < 50 ? '🎯' : accuracy < 100 ? '📍' : '📌';
        const statusText = `${accuracyIcon} ${newLat.toFixed(4)}, ${newLng.toFixed(4)} (±${Math.round(accuracy)}m)`;
        updateLocationStatus(statusText);

        // Add tooltip with timestamp
        const statusElement = document.getElementById('location-status');
        statusElement.title = `Last updated: ${timestamp.toLocaleTimeString()}\nAccuracy: ${Math.round(accuracy)} meters`;

        console.log('Location updated:', { lat: newLat, lng: newLng, accuracy, timestamp });
    };

    // Error callback
    const onLocationError = (error) => {
        console.error('Geolocation error:', error);
        let errorMessage = '⚠️ ';
        
        switch (error.code) {
            case error.PERMISSION_DENIED:
                errorMessage += 'Location access denied';
                break;
            case error.POSITION_UNAVAILABLE:
                errorMessage += 'Position unavailable';
                break;
            case error.TIMEOUT:
                errorMessage += 'Location timeout';
                break;
            default:
                errorMessage += 'Location error';
        }
        
        updateLocationStatus(errorMessage);
    };

    // Options for high accuracy and continuous tracking
    const geoOptions = {
        enableHighAccuracy: true,  // Use GPS if available
        timeout: 10000,            // 10 second timeout
        maximumAge: 0              // Don't use cached position
    };

    // Start watching position (updates automatically when device moves)
    locationWatchId = navigator.geolocation.watchPosition(
        onLocationSuccess,
        onLocationError,
        geoOptions
    );

    console.log('Started continuous location tracking. Watch ID:', locationWatchId);
}

// Stop location tracking (cleanup)
function stopGeolocation() {
    if (locationWatchId !== null) {
        navigator.geolocation.clearWatch(locationWatchId);
        console.log('Stopped location tracking');
        locationWatchId = null;
    }
}

function updateLocationStatus(text) {
    document.getElementById('location-status').textContent = text;
}

function updateProviderStatus(text) {
    document.getElementById('provider-status').textContent = text;
}

async function loadProviderStatus() {
    try {
        const response = await fetch('/health');
        if (response.ok) {
            updateProviderStatus('🤖 Backend ready');
        }
    } catch (error) {
        updateProviderStatus('⚠️ Backend unavailable');
    }
}

// Microphone
function initMicrophone() {
    const micButton = document.getElementById('mic-button');
    
    // Mouse events
    micButton.addEventListener('mousedown', startRecording);
    micButton.addEventListener('mouseup', stopRecording);
    micButton.addEventListener('mouseleave', () => {
        if (isRecording) stopRecording();
    });

    // Touch events for mobile
    micButton.addEventListener('touchstart', (e) => {
        e.preventDefault();
        startRecording();
    });
    micButton.addEventListener('touchend', (e) => {
        e.preventDefault();
        stopRecording();
    });
}

async function startRecording() {
    if (isRecording) return;

    try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        
        // Try webm first, fall back to wav
        const mimeType = MediaRecorder.isTypeSupported('audio/webm') 
            ? 'audio/webm' 
            : 'audio/wav';
        
        mediaRecorder = new MediaRecorder(stream, { mimeType });
        audioChunks = [];

        mediaRecorder.ondataavailable = (event) => {
            audioChunks.push(event.data);
        };

        mediaRecorder.onstop = async () => {
            const audioBlob = new Blob(audioChunks, { type: mimeType });
            await sendVoiceQuery(audioBlob);
            
            // Stop all tracks
            stream.getTracks().forEach(track => track.stop());
        };

        mediaRecorder.start();
        isRecording = true;

        // Update UI
        const micButton = document.getElementById('mic-button');
        micButton.classList.add('recording', 'bg-red-500', 'hover:bg-red-600');
        micButton.classList.remove('bg-blue-500', 'hover:bg-blue-600');
        updateMicStatus('🔴 Recording... Release to send');

    } catch (error) {
        console.error('Microphone error:', error);
        updateMicStatus('❌ Microphone access denied');
    }
}

function stopRecording() {
    if (!isRecording || !mediaRecorder) return;

    mediaRecorder.stop();
    isRecording = false;

    // Update UI
    const micButton = document.getElementById('mic-button');
    micButton.classList.remove('recording', 'bg-red-500', 'hover:bg-red-600');
    micButton.classList.add('bg-blue-500', 'hover:bg-blue-600');
    updateMicStatus('⏳ Processing...');
}

function updateMicStatus(text) {
    document.getElementById('mic-status').textContent = text;
}

// API Calls
async function sendVoiceQuery(audioBlob) {
    try {
        const formData = new FormData();
        formData.append('file', audioBlob, 'recording.webm');
        
        if (userLocation) {
            formData.append('lat', userLocation.lat);
            formData.append('lng', userLocation.lng);
        }

        const headers = getCustomHeaders();

        const response = await fetch('/api/voice-query', {
            method: 'POST',
            headers,
            body: formData
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Voice query failed');
        }

        const data = await response.json();
        displayResults(data);
        updateMicStatus('✓ Done! Press and hold to talk again');

    } catch (error) {
        console.error('Voice query error:', error);
        displayError(error.message);
        updateMicStatus('❌ Error. Try again');
    }
}

async function askText() {
    const input = document.getElementById('text-input');
    const sendBtn = document.getElementById('text-send');
    const text = input?.value.trim() || '';

    if (!text) return;

    try {
        updateMicStatus('⏳ Processing...');
        if (input) input.disabled = true;
        if (sendBtn) {
            sendBtn.disabled = true;
            sendBtn.classList.add('opacity-60', 'cursor-not-allowed');
        }

        const payload = {
            text,
            lat: userLocation?.lat,
            lng: userLocation?.lng
        };

        const headers = {
            'Content-Type': 'application/json',
            ...getCustomHeaders()
        };

        const response = await fetch('/api/text-query', {
            method: 'POST',
            headers,
            body: JSON.stringify(payload)
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Text query failed');
        }

        const data = await response.json();
        displayResults(data);
        if (input) input.value = '';
        updateMicStatus('✓ Done!');

    } catch (error) {
        console.error('Text query error:', error);
        displayError(error.message);
        updateMicStatus('❌ Error');
    } finally {
        if (input) input.disabled = false;
        if (sendBtn) {
            sendBtn.disabled = false;
            sendBtn.classList.remove('opacity-60', 'cursor-not-allowed');
        }
        if (input) input.focus();
    }
}

function initTextHandlers() {
    const input = document.getElementById('text-input');
    const sendBtn = document.getElementById('text-send');
    if (!input) return;

    // Autofocus on load
    setTimeout(() => input.focus(), 0);

    // Enter to send; Ctrl/Cmd+Enter to keep focus after sending
    input.addEventListener('keydown', (event) => {
        if (event.key === 'Enter') {
            const keepFocus = event.ctrlKey || event.metaKey;
            event.preventDefault();
            askText().then(() => {
                if (keepFocus) input.focus();
            });
        }
    });

    if (sendBtn) {
        sendBtn.addEventListener('click', () => askText());
    }
}

function getCustomHeaders() {
    const headers = {};
    
    const provider = document.getElementById('provider-select').value;
    const model = document.getElementById('model-input').value;
    const persona = document.getElementById('persona-select')?.value;

    if (provider) headers['X-LLM-Provider'] = provider;
    if (model) headers['X-LLM-Model'] = model;
    if (persona) headers['X-Assistant-Persona'] = persona;

    return headers;
}

// Display Results
function displayResults(data) {
    const container = document.getElementById('results-container');
    const content = document.getElementById('results-content');

    container.classList.remove('hidden');

    let html = '';

    // Query text
    html += `<div class="mb-4">
        <p class="text-sm text-gray-500 mb-1">Your query:</p>
        <p class="text-lg font-medium">"${data.text}"</p>
    </div>`;

    // Intent badge
    const intentColors = {
        nearest_airport: 'bg-blue-100 text-blue-800',
        metro_advice: 'bg-green-100 text-green-800',
        chit_chat: 'bg-gray-100 text-gray-800',
        unknown: 'bg-yellow-100 text-yellow-800'
    };
    const intentColor = intentColors[data.intent] || 'bg-gray-100 text-gray-800';
    
    html += `<div class="mb-4">
        <span class="inline-block px-3 py-1 rounded-full text-sm font-medium ${intentColor}">
            ${data.intent.replace('_', ' ')}
        </span>
    </div>`;

    // Results based on intent
    if (data.intent === 'nearest_airport' || data.intent === 'metro_advice') {
        html += renderPlaceResults(data);
    } else if (data.intent === 'weather_query') {
        html += renderWeatherResults(data);
    } else if (data.intent === 'landmark_info') {
        html += renderLandmarkInfo(data);
    } else if (data.intent === 'hotel_search') {
        html += renderHotelResults(data);
    } else {
        html += `<div class="p-4 bg-gray-50 rounded-lg">
            <p class="text-gray-700">${data.data?.message || data.reasoning || 'No specific results'}</p>
        </div>`;
    }

    content.innerHTML = html;
    container.scrollIntoView({ behavior: 'smooth', block: 'nearest' });

    // Optionally speak results
    maybeSpeakResults(data);
}

function renderPlaceResults(data) {
    let html = '';

    // Reasoning
    if (data.reasoning) {
        html += `<div class="mb-6 p-4 bg-blue-50 border-l-4 border-blue-500">
            <p class="text-sm text-blue-900">${data.reasoning}</p>
        </div>`;
    }

    // Primary result
    if (data.data?.primary) {
        html += renderPlaceCard(data.data.primary, 'Primary Result', true);
    }

    // Metro best time option
    if (data.data?.best_time_option && data.intent === 'metro_advice') {
        const isDifferent = data.data.primary?.place_id !== data.data.best_time_option.place_id;
        if (isDifferent) {
            html += renderPlaceCard(data.data.best_time_option, 'Fastest Route (Considering Traffic)', true);
        }
    }

    // Alternatives
    const alternatives = data.data?.alternatives || data.data?.by_distance || [];
    if (alternatives.length > 0) {
        html += `<div class="mt-6">
            <h3 class="font-semibold text-gray-800 mb-3">Other Options</h3>
            <div class="space-y-3">`;
        
        alternatives.slice(0, 3).forEach(place => {
            html += renderPlaceCard(place, null, false);
        });
        
        html += `</div></div>`;
    }

    return html;
}

function renderPlaceCard(place, title, isPrimary) {
    const cardClass = isPrimary 
        ? 'bg-gradient-to-r from-blue-50 to-indigo-50 border-2 border-blue-300' 
        : 'bg-gray-50 border border-gray-200';

    let html = `<div class="${cardClass} rounded-lg p-4 mb-3">`;
    
    if (title) {
        html += `<h4 class="font-semibold text-gray-900 mb-2">${title}</h4>`;
    }

    html += `<div class="space-y-2">
        <p class="text-lg font-medium text-gray-900">${place.name}</p>`;

    if (place.vicinity) {
        html += `<p class="text-sm text-gray-600">${place.vicinity}</p>`;
    }

    html += `<div class="flex flex-wrap gap-4 text-sm">`;

    if (place.distance_m !== undefined) {
        const km = (place.distance_m / 1000).toFixed(2);
        html += `<span class="flex items-center text-gray-700">
            📏 <strong class="ml-1">${km} km</strong>
        </span>`;
    }

    if (place.drive_time_text && place.drive_time_text !== 'N/A') {
        html += `<span class="flex items-center text-gray-700">
            🚗 <strong class="ml-1">${place.drive_time_text}</strong>
        </span>`;
    }

    html += `</div>`;

    if (place.maps_url) {
        html += `<a href="${place.maps_url}" target="_blank" 
            class="inline-block mt-3 px-4 py-2 bg-blue-500 hover:bg-blue-600 text-white text-sm font-medium rounded transition-colors">
            Open in Google Maps →
        </a>`;
    }

    html += `</div></div>`;

    return html;
}

function renderWeatherResults(data) {
    let html = '';

    // Check if we have weather data or just a message
    if (data.data?.message) {
        return `<div class="p-4 bg-yellow-50 border-l-4 border-yellow-500 rounded-lg">
            <p class="text-yellow-900">${data.data.message}</p>
        </div>`;
    }

    if (!data.data?.current) {
        return `<div class="p-4 bg-gray-50 rounded-lg">
            <p class="text-gray-700">No weather data available</p>
        </div>`;
    }

    const weather = data.data;
    const current = weather.current;
    const hasName = !!weather.location?.name;
    const coordStr = `${weather.location.lat.toFixed(2)}, ${weather.location.lng.toFixed(2)}`;
    const locationName = hasName ? weather.location.name : coordStr;

    // Main weather card
    html += `<div class="bg-gradient-to-br from-blue-50 to-cyan-50 border-2 border-blue-300 rounded-lg p-6 mb-4">
        <div class="flex items-start justify-between mb-4">
            <div>
                <div class="flex items-baseline gap-3">
                    <h3 class="text-2xl font-bold text-gray-900">${locationName}</h3>
                    <span class="text-xs text-gray-500 whitespace-nowrap">${hasName ? coordStr : ''}</span>
                </div>
                <p class="text-gray-600 text-sm mt-1">${data.reasoning || 'Current weather'}</p>
            </div>`;

    if (weather.icon) {
        html += `<img src="https://openweathermap.org/img/wn/${weather.icon}@2x.png" 
            alt="${weather.description}" class="w-20 h-20">`;
    }

    html += `</div>`;

    // Temperature and description
    html += `<div class="mb-4">
        <div class="flex items-baseline">
            <span class="text-5xl font-bold text-gray-900">${current.temperature}°C</span>
            <span class="text-xl text-gray-600 ml-3">Feels like ${current.feels_like}°C</span>
        </div>`;

    if (weather.description) {
        html += `<p class="text-lg text-gray-700 mt-2 capitalize">${weather.description}</p>`;
    }

    html += `</div>`;

    // Weather details grid
    html += `<div class="grid grid-cols-2 md:grid-cols-3 gap-4 mt-4">`;

    if (current.humidity !== undefined) {
        html += `<div class="bg-white bg-opacity-50 rounded-lg p-3">
            <p class="text-sm text-gray-600">Humidity</p>
            <p class="text-lg font-semibold text-gray-900">${current.humidity}%</p>
        </div>`;
    }

    if (current.wind_speed !== undefined) {
        html += `<div class="bg-white bg-opacity-50 rounded-lg p-3">
            <p class="text-sm text-gray-600">Wind Speed</p>
            <p class="text-lg font-semibold text-gray-900">${current.wind_speed} m/s</p>
        </div>`;
    }

    if (current.pressure !== undefined) {
        html += `<div class="bg-white bg-opacity-50 rounded-lg p-3">
            <p class="text-sm text-gray-600">Pressure</p>
            <p class="text-lg font-semibold text-gray-900">${current.pressure} hPa</p>
        </div>`;
    }

    if (current.visibility !== undefined) {
        const visibilityKm = (current.visibility / 1000).toFixed(1);
        html += `<div class="bg-white bg-opacity-50 rounded-lg p-3">
            <p class="text-sm text-gray-600">Visibility</p>
            <p class="text-lg font-semibold text-gray-900">${visibilityKm} km</p>
        </div>`;
    }

    if (current.clouds !== undefined) {
        html += `<div class="bg-white bg-opacity-50 rounded-lg p-3">
            <p class="text-sm text-gray-600">Cloudiness</p>
            <p class="text-lg font-semibold text-gray-900">${current.clouds}%</p>
        </div>`;
    }

    if (current.uvi !== undefined) {
        html += `<div class="bg-white bg-opacity-50 rounded-lg p-3">
            <p class="text-sm text-gray-600">UV Index</p>
            <p class="text-lg font-semibold text-gray-900">${current.uvi}</p>
        </div>`;
    }

    html += `</div>`;

    // Summary text
    if (weather.summary) {
        html += `<div class="mt-4 p-3 bg-white bg-opacity-50 rounded-lg">
            <p class="text-sm text-gray-700">${weather.summary}</p>
        </div>`;
    }

    html += `</div>`;

    return html;
}

// ---------- Speech Synthesis (TTS) ----------
let speechReady = false;
let speakEnabled = false;
let cachedVoices = [];

function initSpeech() {
    const ttsToggle = document.getElementById('speak-toggle');
    if (ttsToggle) {
        speakEnabled = ttsToggle.checked;
        ttsToggle.addEventListener('change', () => {
            speakEnabled = ttsToggle.checked;
            if (!speakEnabled) speechSynthesis.cancel();
        });
    }

    if ('speechSynthesis' in window) {
        // Preload voices
        window.speechSynthesis.onvoiceschanged = () => {
            cachedVoices = speechSynthesis.getVoices() || [];
            speechReady = true;
        };
        // Trigger voices load
        cachedVoices = speechSynthesis.getVoices() || [];
        speechReady = true;
    } else {
        console.warn('Speech Synthesis not supported in this browser');
    }
}

function maybeSpeakResults(result) {
    if (!speakEnabled || !('speechSynthesis' in window)) return;
    // Prefer the LLM-crafted assistant message if available
    const text = (result && result.assistant_message) 
        ? result.assistant_message 
        : summarizeResultForSpeech(result);
    if (!text) return;
    speak(text);
}

function speak(text) {
    try {
        const utter = new SpeechSynthesisUtterance(text);
        // Persona-based TTS tweaks
        const persona = document.getElementById('persona-select')?.value || 'concise';
        switch (persona) {
            case 'friendly':
                utter.rate = 1.05; utter.pitch = 1.1; break;
            case 'expert':
                utter.rate = 0.95; utter.pitch = 0.95; break;
            case 'enthusiastic':
                utter.rate = 1.15; utter.pitch = 1.2; break;
            case 'calm':
                utter.rate = 0.9; utter.pitch = 0.9; break;
            default:
                utter.rate = 1.0; utter.pitch = 1.0; break;
        }
        utter.volume = 1.0;
        // Prefer a voice by language and gender selection
        const voices = cachedVoices.length ? cachedVoices : (speechSynthesis.getVoices() || []);
        const genderPref = document.getElementById('voice-gender-select')?.value || 'default';
        const enVoices = voices.filter(v => (v.lang || '').toLowerCase().startsWith('en'));
        const matchByName = (list, needles) => list.find(v => needles.some(n => (v.name || '').toLowerCase().includes(n)));

        let selected = null;
        if (genderPref === 'female') {
            selected = matchByName(enVoices, ['female', 'woman', 'samantha', 'victoria', 'zira', 'zira', 'zira']);
            if (!selected) selected = matchByName(voices, ['female', 'woman', 'samantha', 'victoria', 'zira']);
        } else if (genderPref === 'male') {
            selected = matchByName(enVoices, ['male', 'man', 'alex', 'daniel', 'fred']);
            if (!selected) selected = matchByName(voices, ['male', 'man', 'alex', 'daniel', 'fred']);
        }
        // Fallbacks
        if (!selected) selected = enVoices[0] || voices[0] || null;
        if (selected) utter.voice = selected;
        speechSynthesis.cancel();
        speechSynthesis.speak(utter);
    } catch (e) {
        console.warn('TTS failed:', e);
    }
}

function summarizeResultForSpeech(res) {
    if (!res) return '';
    // Base intro
    let parts = [];
    if (res.intent) {
        const intent = res.intent.replace('_', ' ');
        parts.push(`Intent: ${intent}.`);
    }

    switch (res.intent) {
        case 'nearest_airport':
        case 'metro_advice': {
            const primary = res.data?.primary;
            if (primary?.name) {
                const km = primary.distance_m ? (primary.distance_m / 1000).toFixed(1) : null;
                const time = primary.drive_time_text || null;
                let s = `Primary: ${primary.name}`;
                if (km) s += `, ${km} kilometers away`;
                if (time && time !== 'N/A') s += `, driving time ${time}`;
                parts.push(s + '.');
            }
            if (res.reasoning) parts.push(res.reasoning);
            break;
        }
        case 'weather_query': {
            const w = res.data;
            const loc = w?.location?.name;
            const temp = w?.current?.temperature;
            const cond = res.description || w?.description;
            if (temp != null) {
                parts.push(`${cond || 'Current weather'} at ${loc || 'your location'}: ${Math.round(temp)} degrees Celsius.`);
            } else if (w?.message) {
                parts.push(w.message);
            }
            break;
        }
        case 'landmark_info': {
            const p = res.data?.primary;
            if (p?.name) parts.push(`${p.name}.`);
            if (res.reasoning) parts.push(res.reasoning);
            break;
        }
        case 'hotel_search': {
            const p = res.data?.primary;
            if (p?.name) parts.push(`${p.name}.`);
            if (res.reasoning) parts.push(res.reasoning);
            break;
        }
        default: {
            const message = res.data?.message || res.reasoning || '';
            if (message) parts.push(message);
            break;
        }
    }

    // Ensure concise output
    const sentence = parts.join(' ').replace(/\s+/g, ' ').trim();
    return sentence.slice(0, 500);
}

function renderLandmarkInfo(data) {
    let html = '';

    if (data.data?.message) {
        return `<div class="p-4 bg-yellow-50 border-l-4 border-yellow-500 rounded-lg">
            <p class="text-yellow-900">${data.data.message}</p>
        </div>`;
    }

    const place = data.data?.place;
    if (!place) {
        return `<div class="p-4 bg-gray-50 rounded-lg"><p class="text-gray-700">No information available</p></div>`;
    }

    // Main landmark card
    html += `<div class="bg-gradient-to-br from-purple-50 to-pink-50 border-2 border-purple-300 rounded-lg p-6 mb-4">
        <div class="flex justify-between items-start mb-4">
            <div class="flex-1">
                <h3 class="text-2xl font-bold text-gray-900">${place.name}</h3>
                <p class="text-gray-600 text-sm mt-1">${place.address || ''}</p>
            </div>`;

    if (place.rating) {
        html += `<div class="bg-white bg-opacity-70 rounded-lg px-3 py-2 ml-4">
            <div class="flex items-center">
                <span class="text-2xl font-bold text-gray-900">${place.rating}</span>
                <span class="text-yellow-500 ml-1">⭐</span>
            </div>
            <p class="text-xs text-gray-600">${place.total_ratings || 0} reviews</p>
        </div>`;
    }

    html += `</div>`;

    // Summary or description
    if (place.summary) {
        html += `<div class="bg-white bg-opacity-50 rounded-lg p-4 mb-4">
            <p class="text-gray-800">${place.summary}</p>
        </div>`;
    }

    // Details grid
    html += `<div class="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">`;

    if (place.place_type) {
        html += `<div class="bg-white bg-opacity-50 rounded-lg p-3">
            <p class="text-sm text-gray-600">Type</p>
            <p class="text-lg font-semibold text-gray-900 capitalize">${place.place_type}</p>
        </div>`;
    }

    if (place.phone) {
        html += `<div class="bg-white bg-opacity-50 rounded-lg p-3">
            <p class="text-sm text-gray-600">Phone</p>
            <p class="text-lg font-semibold text-gray-900">${place.phone}</p>
        </div>`;
    }

    if (place.opening_hours?.open_now !== undefined) {
        const openStatus = place.opening_hours.open_now ? 'Open Now ✅' : 'Closed ❌';
        html += `<div class="bg-white bg-opacity-50 rounded-lg p-3">
            <p class="text-sm text-gray-600">Status</p>
            <p class="text-lg font-semibold text-gray-900">${openStatus}</p>
        </div>`;
    }

    if (place.website) {
        html += `<div class="bg-white bg-opacity-50 rounded-lg p-3">
            <p class="text-sm text-gray-600">Website</p>
            <a href="${place.website}" target="_blank" class="text-blue-600 hover:underline text-sm">Visit Website →</a>
        </div>`;
    }

    html += `</div>`;

    // Reviews
    if (place.reviews && place.reviews.length > 0) {
        html += `<div class="bg-white bg-opacity-50 rounded-lg p-4 mb-4">
            <h4 class="font-semibold text-gray-900 mb-3">Recent Reviews</h4>`;
        
        place.reviews.forEach(review => {
            html += `<div class="mb-3 pb-3 border-b border-gray-200 last:border-0">
                <div class="flex items-center justify-between mb-1">
                    <span class="font-medium text-gray-900">${review.author}</span>
                    <span class="text-yellow-500">${'⭐'.repeat(review.rating)}</span>
                </div>
                <p class="text-sm text-gray-700">${review.text}</p>
                <p class="text-xs text-gray-500 mt-1">${review.time}</p>
            </div>`;
        });

        html += `</div>`;
    }

    // Action buttons
    html += `<div class="flex gap-2">`;
    if (place.google_maps_url) {
        html += `<a href="${place.google_maps_url}" target="_blank" 
            class="flex-1 bg-blue-500 hover:bg-blue-600 text-white px-4 py-2 rounded-lg text-center font-medium transition-colors">
            View on Google Maps
        </a>`;
    }
    if (place.website) {
        html += `<a href="${place.website}" target="_blank" 
            class="flex-1 bg-purple-500 hover:bg-purple-600 text-white px-4 py-2 rounded-lg text-center font-medium transition-colors">
            Official Website
        </a>`;
    }
    html += `</div>`;

    html += `</div>`;

    return html;
}

function renderHotelResults(data) {
    let html = '';

    if (data.data?.message) {
        return `<div class="p-4 bg-yellow-50 border-l-4 border-yellow-500 rounded-lg">
            <p class="text-yellow-900">${data.data.message}</p>
        </div>`;
    }

    // Single hotel result
    if (data.data?.place) {
        const hotel = data.data.place;
        html += `<div class="bg-gradient-to-br from-green-50 to-teal-50 border-2 border-green-300 rounded-lg p-6">
            <div class="flex justify-between items-start mb-4">
                <div class="flex-1">
                    <h3 class="text-2xl font-bold text-gray-900">${hotel.name}</h3>
                    <p class="text-gray-600 text-sm mt-1">${hotel.address || ''}</p>
                </div>`;

        if (hotel.rating) {
            html += `<div class="bg-white bg-opacity-70 rounded-lg px-3 py-2 ml-4">
                <div class="flex items-center">
                    <span class="text-2xl font-bold text-gray-900">${hotel.rating}</span>
                    <span class="text-yellow-500 ml-1">⭐</span>
                </div>
                <p class="text-xs text-gray-600">${hotel.total_ratings || 0} reviews</p>
            </div>`;
        }

        html += `</div>`;

        // Hotel details
        html += `<div class="grid grid-cols-2 gap-3 mb-4">`;

        if (hotel.price_level !== undefined) {
            const priceSymbols = '$'.repeat(hotel.price_level + 1);
            html += `<div class="bg-white bg-opacity-50 rounded-lg p-3">
                <p class="text-sm text-gray-600">Price Range</p>
                <p class="text-lg font-semibold text-gray-900">${priceSymbols}</p>
            </div>`;
        }

        if (hotel.phone) {
            html += `<div class="bg-white bg-opacity-50 rounded-lg p-3">
                <p class="text-sm text-gray-600">Contact</p>
                <p class="text-sm font-semibold text-gray-900">${hotel.phone}</p>
            </div>`;
        }

        if (hotel.business_status) {
            html += `<div class="bg-white bg-opacity-50 rounded-lg p-3">
                <p class="text-sm text-gray-600">Status</p>
                <p class="text-sm font-semibold text-gray-900 capitalize">${hotel.business_status.replace('_', ' ')}</p>
            </div>`;
        }

        if (hotel.opening_hours?.open_now !== undefined) {
            html += `<div class="bg-white bg-opacity-50 rounded-lg p-3">
                <p class="text-sm text-gray-600">Currently</p>
                <p class="text-sm font-semibold text-gray-900">${hotel.opening_hours.open_now ? 'Open ✅' : 'Closed ❌'}</p>
            </div>`;
        }

        html += `</div>`;

        // Reviews
        if (hotel.reviews && hotel.reviews.length > 0) {
            html += `<div class="bg-white bg-opacity-50 rounded-lg p-4 mb-4">
                <h4 class="font-semibold text-gray-900 mb-3">Guest Reviews</h4>`;
            
            hotel.reviews.forEach(review => {
                html += `<div class="mb-3 pb-3 border-b border-gray-200 last:border-0">
                    <div class="flex items-center justify-between mb-1">
                        <span class="font-medium text-gray-900">${review.author}</span>
                        <span class="text-yellow-500">${'⭐'.repeat(review.rating)}</span>
                    </div>
                    <p class="text-sm text-gray-700">${review.text}</p>
                    <p class="text-xs text-gray-500 mt-1">${review.time}</p>
                </div>`;
            });

            html += `</div>`;
        }

        // Action buttons
        html += `<div class="flex gap-2">`;
        if (hotel.google_maps_url) {
            html += `<a href="${hotel.google_maps_url}" target="_blank" 
                class="flex-1 bg-blue-500 hover:bg-blue-600 text-white px-4 py-2 rounded-lg text-center font-medium">
                View on Google Maps
            </a>`;
        }
        if (hotel.website) {
            html += `<a href="${hotel.website}" target="_blank" 
                class="flex-1 bg-green-500 hover:bg-green-600 text-white px-4 py-2 rounded-lg text-center font-medium">
                Book Now
            </a>`;
        }
        html += `</div></div>`;

        return html;
    }

    // Multiple hotels
    if (data.data?.hotels && data.data.hotels.length > 0) {
        const hotels = data.data.hotels;
        const nearText = data.data.near ? ` near ${data.data.near}` : ' nearby';

        html += `<div class="mb-4">
            <h3 class="text-xl font-bold text-gray-900">Hotels${nearText}</h3>
            <p class="text-gray-600 text-sm">Found ${hotels.length} options</p>
        </div>`;

        hotels.forEach((hotel, index) => {
            html += `<div class="bg-white border-2 border-gray-200 rounded-lg p-4 mb-3">
                <div class="flex justify-between items-start">
                    <div class="flex-1">
                        <h4 class="text-lg font-bold text-gray-900">${hotel.name}</h4>
                        <p class="text-gray-600 text-xs mt-1">${hotel.address || ''}</p>
                    </div>`;

            if (hotel.rating) {
                html += `<div class="bg-gray-50 rounded px-2 py-1 ml-3">
                    <div class="flex items-center">
                        <span class="text-lg font-bold">${hotel.rating}</span>
                        <span class="text-yellow-500 ml-1">⭐</span>
                    </div>
                    <p class="text-xs text-gray-600">${hotel.total_ratings || 0}</p>
                </div>`;
            }

            html += `</div>`;

            // Quick details
            html += `<div class="flex gap-3 mt-3 text-sm">`;
            if (hotel.price_level !== undefined) {
                html += `<span class="text-gray-700">${'$'.repeat(hotel.price_level + 1)}</span>`;
            }
            if (hotel.phone) {
                html += `<span class="text-gray-600">📞 ${hotel.phone}</span>`;
            }
            html += `</div>`;

            // Action button
            if (hotel.google_maps_url) {
                html += `<a href="${hotel.google_maps_url}" target="_blank" 
                    class="inline-block mt-3 bg-blue-500 hover:bg-blue-600 text-white px-4 py-2 rounded text-sm font-medium">
                    View Details →
                </a>`;
            }

            html += `</div>`;
        });

        return html;
    }

    return `<div class="p-4 bg-gray-50 rounded-lg"><p class="text-gray-700">No hotels found</p></div>`;
}

function displayError(message) {
    const container = document.getElementById('results-container');
    const content = document.getElementById('results-content');

    container.classList.remove('hidden');

    content.innerHTML = `
        <div class="p-4 bg-red-50 border-l-4 border-red-500 rounded">
            <p class="text-red-800 font-medium">Error</p>
            <p class="text-red-700 text-sm mt-1">${message}</p>
        </div>
    `;

    container.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}
