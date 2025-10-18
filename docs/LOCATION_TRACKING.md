# Location Tracking Implementation

## Overview

The application now implements **continuous GPS location tracking** in the browser UI, automatically updating when the device moves. API requests still require lat/lng parameters from third-party apps.

## Browser UI (Continuous Tracking)

### Implementation

**API Used:** `navigator.geolocation.watchPosition()`

**Features:**
- Real-time location updates as device moves
- High accuracy GPS mode enabled
- Visual accuracy indicators
- Timestamp tracking
- Automatic cleanup on page unload

### Accuracy Indicators

The UI displays different icons based on GPS accuracy:

- 🎯 **High Accuracy**: < 50 meters
- 📍 **Medium Accuracy**: 50-100 meters  
- 📌 **Low Accuracy**: > 100 meters

### User Experience

1. **Initial Load**: "📍 Acquiring location..."
2. **Success**: "🎯 12.9716, 77.5946 (±23m)"
3. **Hover**: Shows tooltip with last update time and accuracy
4. **Movement**: Automatically updates coordinates when device moves

### Code Structure

```javascript
// State
let locationWatchId = null;  // Track watch ID for cleanup

// Start continuous tracking
locationWatchId = navigator.geolocation.watchPosition(
    onLocationSuccess,
    onLocationError,
    {
        enableHighAccuracy: true,  // Use GPS
        timeout: 10000,            // 10s timeout
        maximumAge: 0              // No cache
    }
);

// Cleanup on page unload
window.addEventListener('beforeunload', () => {
    navigator.geolocation.clearWatch(locationWatchId);
});
```

### Location Data Structure

```javascript
userLocation = {
    lat: 12.9716,           // Latitude
    lng: 77.5946,           // Longitude
    accuracy: 23,           // Accuracy in meters
    timestamp: Date         // Last update timestamp
}
```

## API Requests (Third-Party Apps)

### Requirements

Third-party applications **must provide** `lat` and `lng` parameters:

**Voice Query (Multipart Form):**
```bash
curl -X POST "http://localhost:8000/api/voice-query" \
  -F "file=@audio.webm" \
  -F "lat=12.9716" \
  -F "lng=77.5946"
```

**Text Query (JSON):**
```bash
curl -X POST "http://localhost:8000/api/text-query" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "nearest airport",
    "lat": 12.9716,
    "lng": 77.5946
  }'
```

### Fallback Behavior

If `lat`/`lng` not provided, server uses `DEFAULT_LAT` and `DEFAULT_LNG` from `.env`:

```env
DEFAULT_LAT=12.9716
DEFAULT_LNG=77.5946
```

## Benefits

### For Browser Users
- ✅ No manual coordinate entry needed
- ✅ Always uses current location
- ✅ Perfect for mobile/moving devices
- ✅ Real-time accuracy feedback
- ✅ Works with voice and text queries

### For API Consumers
- ✅ Full control over location data
- ✅ Can send locations different from device
- ✅ Supports server-to-server requests
- ✅ No browser dependencies

## Technical Details

### Browser Permissions

**First Visit:**
1. Browser prompts: "Allow location access?"
2. User grants permission
3. GPS acquisition begins (may take 5-10 seconds)
4. Location displayed with accuracy

**Subsequent Visits:**
- Permission remembered
- Faster acquisition (cached satellite data)

### Update Frequency

Updates are triggered by:
- **Significant movement**: Device moves beyond accuracy threshold
- **Improved accuracy**: GPS lock improves
- **Time interval**: Browser-dependent (typically 1-5 seconds)

### Performance

- **Battery Impact**: Moderate (GPS active)
- **Network**: No additional network calls for location
- **CPU**: Minimal (browser handles GPS)

### Security

- **HTTPS Required**: In production, geolocation requires secure context
- **User Control**: User can revoke permissions anytime
- **Privacy**: Location never sent to server unless query is made

## Error Handling

### Permission Denied
```
⚠️ Location access denied
```
**Solution**: User must grant location permissions in browser settings

### Position Unavailable
```
⚠️ Position unavailable
```
**Solution**: Check GPS/location services enabled on device

### Timeout
```
⚠️ Location timeout
```
**Solution**: May occur indoors or with poor GPS signal, try moving closer to window

## Testing

### Desktop Browser
1. Open DevTools → Sensors tab
2. Override geolocation
3. Change coordinates to simulate movement
4. Watch UI update automatically

### Mobile Device
1. Navigate to site on phone
2. Grant location permissions
3. Walk around with device
4. Observe coordinates update in real-time

### API Testing (No Location Tracking)
```bash
# Test with explicit coordinates
curl -X POST "http://localhost:8000/api/text-query" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "weather",
    "lat": 40.7128,
    "lng": -74.0060
  }'
```

## Browser Compatibility

| Browser | watchPosition | High Accuracy | Notes |
|---------|--------------|---------------|-------|
| Chrome  | ✅ Yes       | ✅ Yes        | Best support |
| Firefox | ✅ Yes       | ✅ Yes        | Full support |
| Safari  | ✅ Yes       | ✅ Yes        | iOS requires HTTPS |
| Edge    | ✅ Yes       | ✅ Yes        | Full support |

## Deployment Considerations

### Development (localhost)
- ✅ Works on HTTP
- ✅ No SSL required
- ✅ Fast testing

### Production (domain)
- ⚠️ **HTTPS Required**
- Must have valid SSL certificate
- Otherwise geolocation blocked by browser

### Mobile Considerations
- Enable "High accuracy" in device location settings
- Grant app/browser location permissions
- Keep GPS enabled for best accuracy
- Indoor locations may have reduced accuracy

## Future Enhancements

Potential improvements:
- [ ] Location history tracking
- [ ] Geofencing alerts
- [ ] Speed/heading detection
- [ ] Background location updates (PWA)
- [ ] Offline location caching
- [ ] Multi-device location sharing
- [ ] Location-based query suggestions

## Summary

✅ **Browser UI**: Automatic continuous GPS tracking with real-time updates  
✅ **API Requests**: Third-party apps provide their own lat/lng  
✅ **Accuracy Indicators**: Visual feedback on GPS quality  
✅ **Movement Detection**: Updates automatically when device moves  
✅ **Clean Implementation**: Proper lifecycle management and cleanup  
